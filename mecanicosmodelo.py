import conexion
from datetime import date


class ModeloMecanicosWeb:

    def __init__(self):
        self.conexion_db = conexion.obtener_conexion()
        self._cache_turnos = None

    def _normalizar_semana_anio(self, semana, anio=None):
        anio_val = int(anio) if anio is not None else date.today().year
        sem_val = int(semana) if str(semana).strip().isdigit() else semana
        return sem_val, anio_val

    def _filas(self, cursor):
        filas = cursor.fetchall()
        if not filas:
            return []
        if isinstance(filas[0], dict):
            return [tuple(f.values()) for f in filas]
        return filas

    def _es_sector_finde(self, sector):
        return "FIN DE SEMANA" in str(sector or "").upper()

    def obtener_sectores_mantenimiento(self):
        """Obtiene sectores de mantenimiento/mecánicos con su planta y tipo_horario."""
        cursor = self.conexion_db.cursor()
        try:
            cursor.execute("""
                SELECT nombre_sector, tipo_horario, requiere_dotacion, COALESCE(planta, '')
                FROM sectores
                WHERE UPPER(TRIM(COALESCE(area, ''))) IN ('MANTENIMIENTO', 'MECANICOS', 'MECÁNICOS')
                ORDER BY id ASC
            """)
            return self._filas(cursor)
        except Exception as e:
            print(f"Error al obtener sectores de mantenimiento: {e}")
            return []
        finally:
            try:
                cursor.close()
            except Exception:
                pass

    def _resolver_sector_mecanicos(self, planta, sector_enviado=None):
        if sector_enviado and str(sector_enviado).strip():
            return str(sector_enviado).strip()

        pla_up = str(planta or "").strip().upper()
        sectores = self.obtener_sectores_mantenimiento()

        for row in sectores:
            nombre_sec = str(row[0] or "").strip()
            planta_sec = str(row[3] or "").strip().upper()
            if pla_up and (pla_up in nombre_sec.upper() or pla_up == planta_sec):
                return nombre_sec

        if "CHOCO" in pla_up:
            return "PLANTA CHOCOLATES"
        if "GOLOS" in pla_up:
            return "PLANTA GOLOSINAS"
        if "VACAC" in pla_up:
            return "PERSONAL DE VACACIONES"
        return str(planta or "").strip()

    def _resolver_planta_desde_sector(self, sector, planta_enviada=None):
        if planta_enviada and str(planta_enviada).strip() and "FIN DE SEMANA" not in str(planta_enviada).upper():
            return str(planta_enviada).strip()

        sec_up = str(sector or "").strip().upper()
        if "CHOCO" in sec_up:
            return "Chocolate"
        if "GOLOS" in sec_up:
            return "Golosinas"
        if "VACAC" in sec_up:
            return "Vacaciones"
        return str(planta_enviada or "").strip()

    def obtener_turnos_por_tipo(self, tipo_horario):
        """Busca los turnos asociados al tipo_horario (con caché)."""
        if self._cache_turnos is None:
            self._cache_turnos = {}
            cursor = self.conexion_db.cursor()
            for tabla in ("tipos_horario", "tipohorario"):
                try:
                    cursor.execute(f"SELECT tipo, horarios_definidos FROM {tabla}")
                    filas = cursor.fetchall()
                    for row in filas:
                        t = row["tipo"] if isinstance(row, dict) else row[0]
                        h = row["horarios_definidos"] if isinstance(row, dict) else row[1]
                        if t and h:
                            clave = str(t).upper().strip()
                            if isinstance(h, list):
                                lista = [str(x).strip() for x in h if str(x).strip()]
                            else:
                                texto = str(h).strip()
                                for sep in ("\n", ";", ","):
                                    if sep in texto:
                                        lista = [p.strip() for p in texto.split(sep) if p.strip()]
                                        break
                                else:
                                    lista = [texto] if texto else []
                            self._cache_turnos[clave] = lista
                    break
                except Exception:
                    self.conexion_db.rollback()
                    continue
            try:
                cursor.close()
            except Exception:
                pass

        return self._cache_turnos.get(str(tipo_horario or "").upper().strip(), [])

    def obtener_mecanicos_disponibles(self, semana=None):
        """Lista el padrón completo de mecánicos desde la tabla maestra mecanicos."""
        cursor = self.conexion_db.cursor()
        try:
            cursor.execute("""
                SELECT id, operario
                FROM mecanicos
                WHERE operario IS NOT NULL
                  AND TRIM(operario) != ''
                ORDER BY operario ASC;
            """)
            filas = cursor.fetchall()
            return [[f[0], f[1]] if not isinstance(f, dict) else [f["id"], f["operario"]] for f in filas]
        finally:
            try:
                cursor.close()
            except Exception:
                pass

    def obtener_asignaciones_semana(self, semana, anio=None):
        cursor = self.conexion_db.cursor()
        try:
            if hasattr(self.conexion_db, "rollback"):
                self.conexion_db.rollback()

            sem_val, anio_val = self._normalizar_semana_anio(semana, anio)
            salida = []

            # 1. Asignaciones semanales desde mecanicos_semanal
            cursor.execute("""
                SELECT s.operario_id, m.operario, s.horario,
                       COALESCE(s.planta, '') AS planta,
                       COALESCE(s.sector, '') AS sector
                FROM mecanicos_semanal s
                INNER JOIN mecanicos m ON s.operario_id = m.id
                WHERE s.semana = %s AND s.anio = %s
                  AND s.horario IS NOT NULL
                  AND TRIM(s.horario) != ''
                ORDER BY s.operario_id ASC, m.operario ASC;
            """, (sem_val, anio_val))
            filas_semana = cursor.fetchall()

            for f in filas_semana:
                if isinstance(f, dict):
                    id_op = f["operario_id"]
                    op = f["operario"]
                    hor = f["horario"]
                    pla = f.get("planta") or ""
                    sec = self._resolver_sector_mecanicos(pla, f.get("sector"))
                else:
                    id_op, op, hor = f[0], f[1], f[2]
                    pla = f[3] if len(f) > 3 else ""
                    sec_raw = f[4] if len(f) > 4 else ""
                    sec = self._resolver_sector_mecanicos(pla, sec_raw)
                salida.append([id_op, op, hor, pla, sec])

            # 2. Asignaciones de fin de semana desde mecanicos_finde
            cursor.execute("""
                SELECT operario_id, operario, turno,
                       COALESCE(planta, '') AS planta,
                       COALESCE(sector, '') AS sector
                FROM mecanicos_finde
                WHERE semana = %s
                ORDER BY operario_id ASC, operario ASC;
            """, (sem_val,))
            filas_finde = cursor.fetchall()

            for f in filas_finde:
                if isinstance(f, dict):
                    id_op = f["operario_id"]
                    op = f["operario"]
                    hor = f["turno"]
                    pla = f.get("planta") or ""
                    sec = f.get("sector") or ""
                else:
                    id_op, op, hor = f[0], f[1], f[2]
                    pla = f[3] if len(f) > 3 else ""
                    sec = f[4] if len(f) > 4 else ""
                salida.append([id_op, op, hor, pla, sec])

            return salida
        finally:
            try:
                cursor.close()
            except Exception:
                pass

    def guardar_asignaciones_mecanicos(self, semana, registros, anio=None):
        cursor = self.conexion_db.cursor()
        sem_val, anio_val = self._normalizar_semana_anio(semana, anio)
        try:
            if hasattr(self.conexion_db, "rollback"):
                self.conexion_db.rollback()

            # Mapa id -> nombre de operario por si el payload llega con 4 elementos sin nombre explícito
            cursor.execute("SELECT id, operario FROM mecanicos;")
            mapa_nombres = {}
            for row in cursor.fetchall():
                if isinstance(row, dict):
                    mapa_nombres[int(row["id"])] = str(row["operario"] or "").strip()
                else:
                    mapa_nombres[int(row[0])] = str(row[1] or "").strip()

            # Limpiamos únicamente esa semana/año en mecanicos_semanal y mecanicos_finde
            cursor.execute(
                "DELETE FROM mecanicos_semanal WHERE semana = %s AND anio = %s;",
                (sem_val, anio_val),
            )
            cursor.execute(
                "DELETE FROM mecanicos_finde WHERE semana = %s;",
                (sem_val,),
            )

            for item in (registros or []):
                if not item or len(item) < 3:
                    continue

                operario_item = None
                if len(item) >= 5:
                    id_op, horario, planta, sector_item, operario_item = item[0], item[1], item[2], item[3], item[4]
                elif len(item) == 4:
                    id_op, horario, planta, sector_item = item[0], item[1], item[2], item[3]
                else:
                    id_op, horario, planta = item[0], item[1], item[2]
                    sector_item = None

                if not id_op:
                    continue

                id_op_val = int(id_op) if str(id_op).strip().isdigit() else id_op
                horario_limpio = str(horario or "").strip()
                sector_resuelto = self._resolver_sector_mecanicos(planta, sector_item)
                planta_resuelta = self._resolver_planta_desde_sector(sector_resuelto, planta)
                nombre_operario = str(operario_item or mapa_nombres.get(int(id_op_val), "")).strip()

                if self._es_sector_finde(sector_resuelto):
                    cursor.execute("""
                        INSERT INTO mecanicos_finde (semana, sector, turno, operario_id, operario, planta, tabla)
                        VALUES (%s, %s, %s, %s, %s, %s, %s);
                    """, (sem_val, sector_resuelto, horario_limpio, id_op_val, nombre_operario, planta_resuelta, "mecanicos_finde"))
                else:
                    cursor.execute("""
                        INSERT INTO mecanicos_semanal (operario_id, anio, semana, horario, sector, planta)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        ON CONFLICT (operario_id, anio, semana)
                        DO UPDATE SET
                            horario = EXCLUDED.horario,
                            sector = EXCLUDED.sector,
                            planta = EXCLUDED.planta,
                            fecha_actualizacion = CURRENT_TIMESTAMP;
                    """, (id_op_val, anio_val, sem_val, horario_limpio, sector_resuelto, planta_resuelta))

            self.conexion_db.commit()
        except Exception:
            if hasattr(self.conexion_db, "rollback"):
                try:
                    self.conexion_db.rollback()
                except Exception:
                    pass
            raise
        finally:
            try:
                cursor.close()
            except Exception:
                pass

    def cerrar_conexion(self):
        if hasattr(self, 'conexion_db') and self.conexion_db:
            try:
                self.conexion_db.close()
            except Exception:
                pass