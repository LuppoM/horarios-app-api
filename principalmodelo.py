from datetime import date, datetime, timedelta, timezone
import conexion


class modeloprincipal:

    def __init__(self, conexion_db=None):
        if conexion_db:
            self.conexion_db = conexion_db
        else:
            self.conexion_db = conexion.obtener_conexion()

    def obtener_numero_semana_personalizado(self, fecha=None):
        """Calcula el número de la próxima semana de producción personalizado (lunes a domingo, sin ISO)."""
        if fecha is None:
            fecha = datetime.now(timezone(timedelta(hours=-3))).date()
        elif isinstance(fecha, datetime):
            fecha = fecha.date()

        fecha_ajustada = fecha + timedelta(days=7)

        primero = date(fecha_ajustada.year, 1, 1)
        primer_lunes = primero + timedelta(days=(7 - primero.weekday()) % 7)
        if fecha_ajustada < primer_lunes:
            primero = date(fecha_ajustada.year - 1, 1, 1)
            primer_lunes = primero + timedelta(days=(7 - primero.weekday()) % 7)

        return ((fecha_ajustada - primer_lunes).days // 7) + 1

    def obtener_estado_programacion(self, semana: str) -> dict:
        """
        Consulta en la tabla estados_programacion si la semana indicada tiene estado FINALIZADO o PENDIENTE.
        """
        cursor = None
        try:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()
            val_semana = str(semana).strip()

            query = """
                SELECT semana, estado, modificado_por, fecha_modificacion 
                FROM estados_programacion 
                WHERE TRIM(CAST(semana AS TEXT)) = %s;
            """
            cursor.execute(query, (val_semana,))
            row = cursor.fetchone()

            if row:
                if hasattr(row, 'get') or isinstance(row, dict):
                    st_val = str(row.get("estado", "PENDIENTE")).strip().upper()
                    mod_por = str(row.get("modificado_por", "")) if row.get("modificado_por") else ""
                    f_mod = str(row.get("fecha_modificacion")) if row.get("fecha_modificacion") else None
                    sem_val = str(row.get("semana", val_semana)).strip()
                else:
                    st_val = str(row[1]).strip().upper() if len(row) > 1 and row[1] else "PENDIENTE"
                    mod_por = str(row[2]) if len(row) > 2 and row[2] else ""
                    f_mod = str(row[3]) if len(row) > 3 and row[3] else None  # <--- Cambio clave aquí
                    sem_val = str(row[0]).strip() if len(row) > 0 and row[0] else val_semana

                return {
                    "semana": sem_val,
                    "estado": st_val,
                    "modificado_por": mod_por,
                    "fecha_modificacion": f_mod
                }

            return {"semana": val_semana, "estado": "PENDIENTE", "modificado_por": "", "fecha_modificacion": None}

        except Exception as e:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()
            print(f"Error crítico al consultar estado de programación para semana {semana}: {e}")
            return {"semana": str(semana), "estado": "PENDIENTE", "modificado_por": "", "fecha_modificacion": None}
        finally:
            if cursor:
                cursor.close()

    def eliminar_datos_semanas_anteriores(self, semana_actual=None, anio_actual=None):
        """Limpieza remota sobre Neon / PostgreSQL.
        Elimina registros de semanas estrictamente ANTERIORES en las 5 tablas *_semanal,
        en las tablas de finde y en dotacion_teorica_horarios.
        NO modifica las tablas maestras (modymoi, mecanicos, analistascalidad, depositomp, depositopt).
        """
        cursor = None
        try:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()

            hoy = datetime.now(timezone(timedelta(hours=-3))).date()
            primero = date(hoy.year, 1, 1)
            primer_lunes = primero + timedelta(days=(7 - primero.weekday()) % 7)
            if hoy < primer_lunes:
                anio_en_curso = hoy.year - 1
                primero = date(anio_en_curso, 1, 1)
                primer_lunes = primero + timedelta(days=(7 - primero.weekday()) % 7)
            else:
                anio_en_curso = hoy.year

            if semana_actual is None:
                semana_actual = ((hoy - primer_lunes).days // 7) + 1

            semana_num = int(semana_actual)
            anio_num = int(anio_actual) if anio_actual is not None else anio_en_curso

            # 1. Eliminar registros anteriores en las 5 tablas *_semanal (respetando año y semana)
            for tabla_semanal in (
                "modymoi_semanal",
                "mecanicos_semanal",
                "analistascalidad_semanal",
                "depositomp_semanal",
                "depositopt_semanal",
            ):
                cursor.execute(
                    f"""
                    DELETE FROM {tabla_semanal}
                    WHERE anio < %s
                       OR (anio = %s AND semana < %s)
                    """,
                    (anio_num, anio_num, semana_num),
                )

            # Filtro seguro para tablas sin columna anio (evita borrar sem 1..4 del año nuevo estando en sem 52/53)
            if semana_num >= 48:
                cond_finde = "(semana_int < %s AND semana_int > 4)"
            elif semana_num <= 4:
                cond_finde = "(semana_int < %s OR semana_int >= 48)"
            else:
                cond_finde = "(semana_int < %s)"

            expr_semana = """(
                CASE
                  WHEN TRIM(CAST(semana AS TEXT)) ~ '^[0-9]+$'
                  THEN CAST(TRIM(CAST(semana AS TEXT)) AS INTEGER)
                  ELSE 0
                END
            )"""
            expr_semana_inicio = """(
                CASE
                  WHEN TRIM(CAST(semana_inicio AS TEXT)) ~ '^[0-9]+$'
                  THEN CAST(TRIM(CAST(semana_inicio AS TEXT)) AS INTEGER)
                  ELSE 0
                END
            )"""

            # 2. Eliminar asignaciones registradas del fin de semana en modymoi_finde para semanas anteriores (<)
            cursor.execute(
                f"""
                DELETE FROM modymoi_finde
                WHERE semana IS NOT NULL
                  AND {cond_finde.replace('semana_int', expr_semana)}
                """,
                (semana_num,),
            )

            # 3. Eliminar asignaciones registradas del fin de semana en las 4 áreas MOI para semanas anteriores (<)
            for tabla_finde in (
                "depositomp_finde",
                "depositopt_finde",
                "analistascalidad_finde",
                "mecanicos_finde",
            ):
                cursor.execute(
                    f"""
                    DELETE FROM {tabla_finde}
                    WHERE semana IS NOT NULL
                      AND {cond_finde.replace('semana_int', expr_semana)}
                    """,
                    (semana_num,),
                )

            # 4. Eliminar límites de dotación programada/teórica de semanas anteriores (<)
            cursor.execute(
                f"""
                DELETE FROM dotacion_teorica_horarios
                WHERE semana_inicio IS NOT NULL
                  AND {cond_finde.replace('semana_int', expr_semana_inicio)}
                """,
                (semana_num,),
            )

            self.conexion_db.commit()
            print(f"Limpieza ejecutada exitosamente para semanas anteriores a {semana_num}/{anio_num}.")

        except Exception as e:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()
            print(f"Error al limpiar semanas anteriores en Supabase: {e}")
        finally:
            if cursor:
                cursor.close()

    def obtener_dotacion_teorica(self, semana=None):
        """
        Obtiene los registros de dotación teórica/programada para la semana especificada.
        Si no se pasa semana, calcula la semana actual de producción.
        """
        if semana is None:
            semana = self.obtener_numero_semana_personalizado()

        cursor = None
        try:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()
            query = """
                SELECT id, sector, "06:00 a 14:00", "14:00 a 22:00", "22:00 a 06:00", semana_inicio, planta
                FROM dotacion_teorica_horarios
                WHERE (
                    CASE 
                      WHEN TRIM(CAST(semana_inicio AS TEXT)) ~ '^[0-9]+$' 
                      THEN CAST(TRIM(CAST(semana_inicio AS TEXT)) AS INTEGER) 
                      ELSE 0 
                    END
                ) = %s
                ORDER BY id ASC;
            """
            cursor.execute(query, (int(semana),))
            filas = cursor.fetchall()

            dotaciones = []
            for f in filas:
                dotaciones.append({
                    "id": f[0],
                    "sector": f[1],
                    "turno_06_14": f[2],
                    "turno_14_22": f[3],
                    "turno_22_06": f[4],
                    "semana_inicio": f[5],
                    "planta": f[6] if len(f) > 6 else ""
                })
            return dotaciones

        except Exception as e:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()
            print(f"Error al obtener dotación teórica para la semana {semana}: {e}")
            return []
        finally:
            if cursor:
                cursor.close()

    def guardar_dotacion_lote(self, lista_dotaciones, semana=None):
        """
        Guarda o actualiza masivamente los registros de dotación programada para una semana.
        """
        if semana is None:
            semana = self.obtener_numero_semana_personalizado()

        cursor = None
        try:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()
            for item in lista_dotaciones:
                query = """
                    INSERT INTO dotacion_teorica_horarios 
                        (sector, "06:00 a 14:00", "14:00 a 22:00", "22:00 a 06:00", semana_inicio, planta)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (sector, semana_inicio) 
                    DO UPDATE SET 
                        "06:00 a 14:00" = EXCLUDED."06:00 a 14:00",
                        "14:00 a 22:00" = EXCLUDED."14:00 a 22:00",
                        "22:00 a 06:00" = EXCLUDED."22:00 a 06:00",
                        planta = EXCLUDED.planta;
                """
                cursor.execute(query, (
                    item.get('sector'),
                    item.get('t06_14', 0),
                    item.get('t14_22', 0),
                    item.get('t22_06', 0),
                    str(semana),
                    item.get('planta', '')
                ))
            self.conexion_db.commit()
            return True

        except Exception as e:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()
            print(f"Error al guardar lote de dotación teórica: {e}")
            return False
        finally:
            if cursor:
                cursor.close()

    def cerrar_conexion(self):
        if hasattr(self, 'conexion_db') and self.conexion_db:
            try:
                self.conexion_db.close()
            except Exception:
                pass