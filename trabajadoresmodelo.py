import conexion


class TrabajadoresModel:
    # Mapeo de clave de área -> (nombre_tabla_en_bd, tiene_columna_calificacion)
    MAPA_TABLAS = {
        "produccion": ("modymoi", True),
        "modymoi": ("modymoi", True),
        "mantenimiento": ("mecanicos", False),
        "mecanicos": ("mecanicos", False),
        "calidad": ("analistascalidad", False),
        "analistascalidad": ("analistascalidad", False),
        "depositomp": ("depositomp", False),
        "depositopt": ("depositopt", False),
    }

    def __init__(self, conexion_db=None):
        self.conexion_db = conexion_db if conexion_db else conexion.obtener_conexion()

    def _resolver_tabla(self, area: str):
        clave = str(area or "").strip().lower()
        if clave not in self.MAPA_TABLAS:
            raise ValueError(f"Área / tabla no válida: {area}")
        return self.MAPA_TABLAS[clave]

    def listar(self, area: str, filtro: str = ""):
        tabla, tiene_calif = self._resolver_tabla(area)
        cursor = None
        try:
            if hasattr(self.conexion_db, "rollback"):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()
            params = []

            if tiene_calif:
                query = f"""
                    SELECT
                        id AS id,
                        COALESCE(calificacion_mano_obra::text, 'MOD') AS calificacion_mano_obra,
                        COALESCE(operario::text, '') AS operario
                    FROM {tabla}
                    WHERE 1=1
                """
            else:
                query = f"""
                    SELECT
                        id AS id,
                        'MOI' AS calificacion_mano_obra,
                        COALESCE(operario::text, '') AS operario
                    FROM {tabla}
                    WHERE 1=1
                """

            if filtro and str(filtro).strip():
                query += " AND operario::text ILIKE %s"
                params.append(f"%{str(filtro).strip()}%")

            query += " ORDER BY operario ASC"
            cursor.execute(query, params if params else None)
            filas = cursor.fetchall()

            resultado = []
            for f in filas:
                if isinstance(f, dict):
                    resultado.append({
                        "id": f.get("id"),
                        "calificacion_mano_obra": f.get("calificacion_mano_obra", "MOD" if tiene_calif else "MOI"),
                        "operario": f.get("operario", ""),
                    })
                else:
                    resultado.append({
                        "id": f[0],
                        "calificacion_mano_obra": f[1],
                        "operario": f[2],
                    })
            return resultado
        except Exception as e:
            if hasattr(self.conexion_db, "rollback"):
                self.conexion_db.rollback()
            print(f"Error al listar trabajadores en {tabla}: {e}")
            raise
        finally:
            if cursor:
                cursor.close()

    def agregar(self, area: str, operario: str, calificacion: str = "MOD"):
        tabla, tiene_calif = self._resolver_tabla(area)
        nombre = str(operario or "").strip()
        if not nombre:
            return False, "El nombre del operario no puede estar vacío."

        cursor = None
        try:
            if hasattr(self.conexion_db, "rollback"):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()
            if tiene_calif:
                calif = str(calificacion or "MOD").strip().upper()
                if calif not in ("MOD", "MOI"):
                    calif = "MOD"
                cursor.execute(
                    f"INSERT INTO {tabla} (calificacion_mano_obra, operario) VALUES (%s, %s)",
                    (calif, nombre),
                )
            else:
                cursor.execute(
                    f"INSERT INTO {tabla} (operario) VALUES (%s)",
                    (nombre,),
                )
            self.conexion_db.commit()
            return True, "Trabajador agregado correctamente."
        except Exception as e:
            if hasattr(self.conexion_db, "rollback"):
                self.conexion_db.rollback()
            print(f"Error al agregar trabajador en {tabla}: {e}")
            return False, str(e)
        finally:
            if cursor:
                cursor.close()

    def modificar(self, area: str, id_trabajador: int, operario: str, calificacion: str = "MOD"):
        tabla, tiene_calif = self._resolver_tabla(area)
        nombre = str(operario or "").strip()
        if not nombre:
            return False, "El nombre del operario no puede estar vacío."

        cursor = None
        try:
            if hasattr(self.conexion_db, "rollback"):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()
            if tiene_calif:
                calif = str(calificacion or "MOD").strip().upper()
                if calif not in ("MOD", "MOI"):
                    calif = "MOD"
                cursor.execute(
                    f"""
                    UPDATE {tabla}
                    SET calificacion_mano_obra = %s, operario = %s
                    WHERE id = %s
                    """,
                    (calif, nombre, int(id_trabajador)),
                )
            else:
                cursor.execute(
                    f"""
                    UPDATE {tabla}
                    SET operario = %s
                    WHERE id = %s
                    """,
                    (nombre, int(id_trabajador)),
                )
            self.conexion_db.commit()
            return True, "Trabajador modificado correctamente."
        except Exception as e:
            if hasattr(self.conexion_db, "rollback"):
                self.conexion_db.rollback()
            print(f"Error al modificar trabajador en {tabla}: {e}")
            return False, str(e)
        finally:
            if cursor:
                cursor.close()

    def eliminar(self, area: str, id_trabajador: int):
        tabla, _ = self._resolver_tabla(area)
        cursor = None
        try:
            if hasattr(self.conexion_db, "rollback"):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()
            cursor.execute(f"DELETE FROM {tabla} WHERE id = %s", (int(id_trabajador),))
            self.conexion_db.commit()
            return True, "Trabajador eliminado correctamente."
        except Exception as e:
            if hasattr(self.conexion_db, "rollback"):
                self.conexion_db.rollback()
            print(f"Error al eliminar trabajador en {tabla}: {e}")
            return False, "No se pudo eliminar (puede tener horarios históricos asociados)."
        finally:
            if cursor:
                cursor.close()

    def cerrar_conexion(self):
        if self.conexion_db:
            try:
                self.conexion_db.close()
            except Exception:
                pass