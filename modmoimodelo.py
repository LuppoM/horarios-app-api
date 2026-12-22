import conexion
from principalmodelo import modeloprincipal


class ModMoiModel:

    # Mapeo exacto según los valores de 'area' (y 'usuario') en la tabla usuarios
    MAPA_TABLA_POR_AREA = {
        "produccion": "modymoi",
        "producción": "modymoi",
        "mantenimiento": "mecanicos",
        "mecanicos": "mecanicos",
        "mecánicos": "mecanicos",
        "calidad": "analistascalidad",
        "analistascalidad": "analistascalidad",
        "deposito materia prima": "depositomp",
        "depósito materia prima": "depositomp",
        "depositomp": "depositomp",
        "deposito mp": "depositomp",
        "depósito mp": "depositomp",
        "deposito producto terminado": "depositopt",
        "depósito producto terminado": "depositopt",
        "depositopt": "depositopt",
        "deposito pt": "depositopt",
        "depósito pt": "depositopt",
    }

    # Relación tabla maestra -> su tabla *_semanal
    MAPA_BASE_A_SEMANAL = {
        "modymoi": "modymoi_semanal",
        "mecanicos": "mecanicos_semanal",
        "analistascalidad": "analistascalidad_semanal",
        "depositomp": "depositomp_semanal",
        "depositopt": "depositopt_semanal",
    }

    TABLAS_FINDE_MOI = (
        "depositomp_finde",
        "depositopt_finde",
        "analistascalidad_finde",
        "mecanicos_finde",
    )

    TABLAS_AREA_MOI = (
        "mecanicos",
        "analistascalidad",
        "depositomp",
        "depositopt",
        "depositomp_finde",
        "depositopt_finde",
        "analistascalidad_finde",
        "mecanicos_finde",
    )

    TODAS_LAS_TABLAS = (
        "modymoi",
        "mecanicos",
        "analistascalidad",
        "depositomp",
        "depositopt",
        "depositomp_finde",
        "depositopt_finde",
        "analistascalidad_finde",
        "mecanicos_finde",
    )

    # Mapeo normalizado de vistas -> tabla específica
    MAPA_VISTAS_TABLA = {
        "mecanicos": "mecanicos",
        "mecánicos": "mecanicos",
        "mecanicosfinde": "mecanicos_finde",
        "mecanicos_finde": "mecanicos_finde",
        "mecanicos fin de semana": "mecanicos_finde",
        "mecánicos fin de semana": "mecanicos_finde",
        "calidad": "analistascalidad",
        "calidadfinde": "analistascalidad_finde",
        "calidad_finde": "analistascalidad_finde",
        "calidad fin de semana": "analistascalidad_finde",
        "analistascalidad_finde": "analistascalidad_finde",
        "depositomp": "depositomp",
        "deposito mp": "depositomp",
        "deposito materia prima": "depositomp",
        "depositompfinde": "depositomp_finde",
        "depositomp_finde": "depositomp_finde",
        "deposito mp finde": "depositomp_finde",
        "deposito mp fin de semana": "depositomp_finde",
        "depósito mp fin de semana": "depositomp_finde",
        "dp fin de semana": "depositomp_finde",
        "depositopt": "depositopt",
        "deposito pt": "depositopt",
        "deposito producto terminado": "depositopt",
        "depositoptfinde": "depositopt_finde",
        "depositopt_finde": "depositopt_finde",
        "deposito pt finde": "depositopt_finde",
        "deposito pt fin de semana": "depositopt_finde",
        "depósito pt fin de semana": "depositopt_finde",
    }

    # Relación tabla base del área -> su tabla finde correspondiente
    MAPA_BASE_A_FINDE = {
        "mecanicos": "mecanicos_finde",
        "analistascalidad": "analistascalidad_finde",
        "depositomp": "depositomp_finde",
        "depositopt": "depositopt_finde",
    }

    COLUMNAS_CONSOLIDADO = [
        "id",
        "calificacion_mano_obra",
        "operario",
        "semana",
        "Horario",
        "Sector",
        "Planta",
    ]

    def __init__(self, conexion_db=None):
        if conexion_db:
            self.conexion_db = conexion_db
        else:
            self.conexion_db = conexion.obtener_conexion()

        self._modelo_principal = modeloprincipal(self.conexion_db)

    def _resolver_semana(self, semana_actual=None):
        """Devuelve la semana en formato string. Si no se envía, usa la semana actual."""
        if semana_actual is not None and str(semana_actual).strip() != "":
            return str(semana_actual).strip()
        try:
            sem = self.obtener_numero_semana_personalizado()
            if sem is not None and str(sem).strip() != "":
                return str(sem).strip()
        except Exception as e:
            print(f"Error al calcular semana actual en ModMoiModel: {e}")
        return None

    def _es_admin(self, area=None):
        if not area:
            return False
        return str(area).strip().lower() in {"admin", "administrador", "todos", "*"}

    def _es_produccion(self, area=None):
        if not area:
            return True  # Compatibilidad si no se envía área
        return str(area).strip().lower() in {"produccion", "producción"}

    def _es_rrhh(self, area=None):
        if not area:
            return False
        val = str(area).strip().lower()
        return val in {"rrhh", "rr.hh.", "rr.hh", "recursos humanos", "recursoshumanos"} or "rrhh" in val or "recursos humanos" in val

    def _puede_ver_consolidado_total(self, area=None):
        return self._es_admin(area) or self._es_rrhh(area)

    def _resolver_tabla_desde_vista(self, vista=None):
        if not vista:
            return None
        return self.MAPA_VISTAS_TABLA.get(str(vista).strip().lower())

    def _resolver_tabla_por_area(self, area=None):
        """Devuelve la tabla asignada al área del usuario (o 'ALL' si es admin o rrhh)."""
        if self._puede_ver_consolidado_total(area):
            return "ALL"
        if not area:
            return "modymoi"
        clave = str(area).strip().lower()
        return self.MAPA_TABLA_POR_AREA.get(clave, "modymoi")

    def obtener_numero_semana_personalizado(self, fecha=None):
        return self._modelo_principal.obtener_numero_semana_personalizado(fecha)

    def limpiar_semanas_anteriores(self, semana_actual=None):
        """Ejecuta la limpieza sobre Supabase reutilizando la conexión activa."""
        try:
            self._modelo_principal.conexion_db = self.conexion_db
            self._modelo_principal.eliminar_datos_semanas_anteriores(semana_actual=semana_actual)
        except Exception as e:
            print(f"Error al ejecutar limpieza desde ModMoiModel: {e}")

    def _formatear_filas_consolidado(self, filas):
        datos = []
        for f in filas:
            if isinstance(f, dict):
                datos.append([
                    f.get("id"),
                    f.get("calificacion_mano_obra"),
                    f.get("operario"),
                    f.get("semana"),
                    f.get("Horario"),
                    f.get("Sector"),
                    f.get("Planta"),
                ])
            else:
                fila_lst = list(f)
                datos.append(fila_lst[:7])
        return datos

    def _obtener_datos_modymoi(self, filtro_columna=None, filtro_valor=None, semana_actual=None):
        """Consulta modymoi_semanal (Producción) cruzada con modymoi para el nombre, filtrando por semana."""
        cursor = None
        columnas = list(self.COLUMNAS_CONSOLIDADO)
        semana_filtro = self._resolver_semana(semana_actual)
        try:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()

            query_base = """
                SELECT 
                    s.id,
                    COALESCE(m.calificacion_mano_obra::text, 'MOD') AS calificacion_mano_obra,
                    m.operario,
                    COALESCE(s.semana::text, '') AS semana,
                    COALESCE(s.horario::text, '') AS "Horario",
                    COALESCE(s.sector::text, '') AS "Sector",
                    COALESCE(s.planta::text, '') AS "Planta"
                FROM modymoi_semanal s
                INNER JOIN modymoi m ON s.operario_id = m.id
                WHERE 1=1
            """
            params = []

            if semana_filtro:
                query_base += " AND s.semana::text = %s"
                params.append(semana_filtro)

            if filtro_columna and filtro_valor:
                col_map = {
                    "id": "s.id",
                    "calificacion_mano_obra": "m.calificacion_mano_obra",
                    "operario": "m.operario",
                    "semana": "s.semana",
                    "horario": "s.horario",
                    "sector": "s.sector",
                    "planta": "s.planta",
                }
                col_filtro = col_map.get(str(filtro_columna).strip().lower())
                if col_filtro:
                    query_base += f" AND {col_filtro}::text ILIKE %s"
                    params.append("%" + str(filtro_valor) + "%")

            query_base += " ORDER BY m.operario ASC"
            cursor.execute(query_base, params if params else None)

            filas = cursor.fetchall()
            return columnas, self._formatear_filas_consolidado(filas)

        except Exception as e:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()
            print(f"Error al consultar modymoi_semanal en Supabase: {e}")
            return columnas, []
        finally:
            if cursor:
                cursor.close()

    def obtener_datos(self, filtro_columna=None, filtro_valor=None, semana_actual=None, area=None, vista="Semana"):
        """
        Selecciona la consulta según el usuario (area) y la vista:
        - produccion -> modymoi_semanal (Semana) o modymoi_finde (Fin de Semana)
        - mantenimiento -> mecanicos_semanal o mecanicos_finde
        - calidad -> analistascalidad_semanal o analistascalidad_finde
        - depositomp -> depositomp_semanal o depositomp_finde
        - depositopt -> depositopt_semanal o depositopt_finde
        - admin / rrhh -> cualquiera de las vistas anteriores
        """
        vista_norm = str(vista or "Semana").strip().lower()
        tabla_usuario = self._resolver_tabla_por_area(area)
        tabla_vista = self._resolver_tabla_desde_vista(vista_norm)
        semana_filtro = self._resolver_semana(semana_actual)

        # 1. Vista Fin de Semana (Producción): habilitada para Producción, Admin y RRHH
        if vista_norm == "fin de semana":
            if self._puede_ver_consolidado_total(area) or self._es_produccion(area):
                return self.obtener_datos_finde(
                    filtro_columna=filtro_columna,
                    filtro_valor=filtro_valor,
                    semana_actual=semana_filtro,
                    area=area,
                )
            return self._obtener_datos_tabla_area_moi(
                nombre_tabla=tabla_usuario,
                filtro_columna=filtro_columna,
                filtro_valor=filtro_valor,
                semana_actual=semana_filtro,
            )

        # 2. Usuario Admin / RRHH: accede a cualquier vista MOI (semana o finde) o a modymoi_semanal
        if tabla_usuario == "ALL":
            if tabla_vista:
                return self._obtener_datos_tabla_area_moi(
                    nombre_tabla=tabla_vista,
                    filtro_columna=filtro_columna,
                    filtro_valor=filtro_valor,
                    semana_actual=semana_filtro,
                )
            return self._obtener_datos_modymoi(
                filtro_columna=filtro_columna,
                filtro_valor=filtro_valor,
                semana_actual=semana_filtro,
            )

        # 3. Usuarios de áreas MOI (mantenimiento, calidad, depositomp, depositopt)
        if tabla_usuario != "modymoi":
            tabla_finde_area = self.MAPA_BASE_A_FINDE.get(tabla_usuario)
            if tabla_vista and tabla_vista == tabla_finde_area:
                return self._obtener_datos_tabla_area_moi(
                    nombre_tabla=tabla_finde_area,
                    filtro_columna=filtro_columna,
                    filtro_valor=filtro_valor,
                    semana_actual=semana_filtro,
                )
            return self._obtener_datos_tabla_area_moi(
                nombre_tabla=tabla_usuario,
                filtro_columna=filtro_columna,
                filtro_valor=filtro_valor,
                semana_actual=semana_filtro,
            )

        # 4. Usuario Producción -> tabla modymoi_semanal
        return self._obtener_datos_modymoi(
            filtro_columna=filtro_columna,
            filtro_valor=filtro_valor,
            semana_actual=semana_filtro,
        )

    def _obtener_datos_todas_las_areas(self, filtro_columna=None, filtro_valor=None, semana_actual=None):
        """Unifica las 5 tablas *_semanal (modymoi_semanal + 4 áreas MOI *_semanal), filtrando por semana."""
        columnas = list(self.COLUMNAS_CONSOLIDADO)
        semana_filtro = self._resolver_semana(semana_actual)

        cursor = None
        try:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()

            query_base = """
                SELECT
                    id,
                    calificacion_mano_obra,
                    operario,
                    semana,
                    "Horario",
                    "Sector",
                    "Planta"
                FROM (
                    SELECT 
                        s.id,
                        COALESCE(b.calificacion_mano_obra::text, 'MOD') AS calificacion_mano_obra,
                        b.operario,
                        COALESCE(s.semana::text, '') AS semana,
                        COALESCE(s.horario::text, '') AS "Horario",
                        COALESCE(s.sector::text, '') AS "Sector",
                        COALESCE(s.planta::text, '') AS "Planta",
                        'modymoi' AS origen_tabla
                    FROM modymoi_semanal s
                    INNER JOIN modymoi b ON s.operario_id = b.id
                    UNION ALL
                    SELECT 
                        s.id,
                        'MOI' AS calificacion_mano_obra,
                        b.operario,
                        COALESCE(s.semana::text, '') AS semana,
                        COALESCE(s.horario::text, '') AS "Horario",
                        COALESCE(s.sector::text, '') AS "Sector",
                        COALESCE(s.planta::text, '') AS "Planta",
                        'mecanicos' AS origen_tabla
                    FROM mecanicos_semanal s
                    INNER JOIN mecanicos b ON s.operario_id = b.id
                    UNION ALL
                    SELECT 
                        s.id,
                        'MOI' AS calificacion_mano_obra,
                        b.operario,
                        COALESCE(s.semana::text, '') AS semana,
                        COALESCE(s.horario::text, '') AS "Horario",
                        COALESCE(s.sector::text, '') AS "Sector",
                        COALESCE(s.planta::text, '') AS "Planta",
                        'analistascalidad' AS origen_tabla
                    FROM analistascalidad_semanal s
                    INNER JOIN analistascalidad b ON s.operario_id = b.id
                    UNION ALL
                    SELECT 
                        s.id,
                        'MOI' AS calificacion_mano_obra,
                        b.operario,
                        COALESCE(s.semana::text, '') AS semana,
                        COALESCE(s.horario::text, '') AS "Horario",
                        COALESCE(s.sector::text, '') AS "Sector",
                        COALESCE(s.planta::text, '') AS "Planta",
                        'depositomp' AS origen_tabla
                    FROM depositomp_semanal s
                    INNER JOIN depositomp b ON s.operario_id = b.id
                    UNION ALL
                    SELECT 
                        s.id,
                        'MOI' AS calificacion_mano_obra,
                        b.operario,
                        COALESCE(s.semana::text, '') AS semana,
                        COALESCE(s.horario::text, '') AS "Horario",
                        COALESCE(s.sector::text, '') AS "Sector",
                        COALESCE(s.planta::text, '') AS "Planta",
                        'depositopt' AS origen_tabla
                    FROM depositopt_semanal s
                    INNER JOIN depositopt b ON s.operario_id = b.id
                ) AS unificado
                WHERE 1=1
            """
            params = []

            if semana_filtro:
                query_base += " AND semana::text = %s"
                params.append(semana_filtro)

            if filtro_columna and filtro_valor:
                col_map = {
                    "id": "id",
                    "calificacion_mano_obra": "calificacion_mano_obra",
                    "operario": "operario",
                    "semana": "semana",
                    "horario": '"Horario"',
                    "horario_semana": '"Horario"',
                    "sector": '"Sector"',
                    "sector_semana": '"Sector"',
                    "planta": '"Planta"',
                    "planta_semana": '"Planta"',
                    "origen_tabla": "origen_tabla",
                    "area": "origen_tabla",
                }
                col_filtro = col_map.get(filtro_columna.lower())
                if col_filtro:
                    query_base += f" AND {col_filtro}::text ILIKE %s"
                    params.append("%" + str(filtro_valor) + "%")

            query_base += " ORDER BY operario ASC"
            cursor.execute(query_base, params if params else None)

            filas = cursor.fetchall()
            return columnas, self._formatear_filas_consolidado(filas)
        except Exception as e:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()
            print(f"Error al consultar todas las áreas en Supabase: {e}")
            return columnas, []
        finally:
            if cursor:
                cursor.close()

    def _obtener_datos_tabla_area_moi(self, nombre_tabla, filtro_columna=None, filtro_valor=None, semana_actual=None):
        """
        Consulta genérica para las tablas MOI de áreas específicas (semana y finde):
        mecanicos_semanal, analistascalidad_semanal, depositomp_semanal, depositopt_semanal y sus *_finde.
        """
        if nombre_tabla not in self.TABLAS_AREA_MOI:
            raise ValueError(f"Tabla MOI no permitida: {nombre_tabla}")

        if nombre_tabla in self.TABLAS_FINDE_MOI:
            return self._obtener_datos_tabla_finde_moi(
                nombre_tabla=nombre_tabla,
                filtro_columna=filtro_columna,
                filtro_valor=filtro_valor,
                semana_actual=semana_actual,
            )

        tabla_semanal = self.MAPA_BASE_A_SEMANAL[nombre_tabla]
        columnas = list(self.COLUMNAS_CONSOLIDADO)
        semana_filtro = self._resolver_semana(semana_actual)

        cursor = None
        try:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()

            query_base = f"""
                SELECT 
                    s.id,
                    'MOI' AS calificacion_mano_obra,
                    b.operario,
                    COALESCE(s.semana::text, '') AS semana,
                    COALESCE(s.horario::text, '') AS "Horario",
                    COALESCE(s.sector::text, '') AS "Sector",
                    COALESCE(s.planta::text, '') AS "Planta"
                FROM {tabla_semanal} s
                INNER JOIN {nombre_tabla} b ON s.operario_id = b.id
                WHERE 1=1
            """
            params = []

            if semana_filtro:
                query_base += " AND s.semana::text = %s"
                params.append(semana_filtro)

            if filtro_columna and filtro_valor:
                col_map = {
                    "horario": "s.horario",
                    "horario_semana": "s.horario",
                    "sector": "s.sector",
                    "sector_semana": "s.sector",
                    "planta": "s.planta",
                    "planta_semana": "s.planta",
                    "operario": "b.operario",
                    "semana": "s.semana",
                    "id": "s.id"
                }
                col_filtro = col_map.get(filtro_columna.lower())
                if col_filtro:
                    query_base += f" AND {col_filtro}::text ILIKE %s"
                    params.append("%" + str(filtro_valor) + "%")

            query_base += " ORDER BY b.operario ASC"
            cursor.execute(query_base, params if params else None)

            filas = cursor.fetchall()
            return columnas, self._formatear_filas_consolidado(filas)
        except Exception as e:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()
            print(f"Error al consultar {tabla_semanal} en Supabase: {e}")
            return columnas, []
        finally:
            if cursor:
                cursor.close()

    def _obtener_datos_tabla_finde_moi(self, nombre_tabla, filtro_columna=None, filtro_valor=None, semana_actual=None):
        """Consulta genérica para depositomp_finde, depositopt_finde, analistascalidad_finde y mecanicos_finde."""
        if nombre_tabla not in self.TABLAS_FINDE_MOI:
            raise ValueError(f"Tabla finde MOI no permitida: {nombre_tabla}")

        columnas = list(self.COLUMNAS_CONSOLIDADO)
        semana_filtro = self._resolver_semana(semana_actual)
        cursor = None
        try:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()
            planta_expr = """COALESCE(
                NULLIF(TRIM(planta::text), ''),
                CASE
                    WHEN UPPER(COALESCE(sector::text, '')) LIKE '%%CHOCOLATE%%' THEN 'Chocolate'
                    WHEN UPPER(COALESCE(sector::text, '')) LIKE '%%GOLOSINA%%' THEN 'Golosinas'
                    ELSE ''
                END
            )"""

            query_base = f"""
                SELECT 
                    id,
                    'MOI' AS calificacion_mano_obra,
                    COALESCE(operario::text, '') AS operario,
                    COALESCE(semana::text, '') AS semana,
                    COALESCE(turno::text, '') AS horario,
                    COALESCE(sector::text, '') AS sector,
                    {planta_expr} AS planta
                FROM {nombre_tabla}
                WHERE 1=1
            """
            params = []

            if semana_filtro:
                query_base += " AND semana::text = %s"
                params.append(semana_filtro)

            if filtro_columna and filtro_valor:
                col_map = {
                    "id": "id",
                    "calificacion_mano_obra": "'MOI'",
                    "operario": "COALESCE(operario::text, '')",
                    "semana": "COALESCE(semana::text, '')",
                    "horario": "COALESCE(turno::text, '')",
                    "horario_semana": "COALESCE(turno::text, '')",
                    "sector": "COALESCE(sector::text, '')",
                    "sector_semana": "COALESCE(sector::text, '')",
                    "planta": planta_expr,
                    "planta_semana": planta_expr,
                }
                col_filtro = col_map.get(filtro_columna.lower())
                if col_filtro:
                    query_base += f" AND ({col_filtro})::text ILIKE %s"
                    params.append("%" + str(filtro_valor) + "%")

            query_base += " ORDER BY operario ASC"
            cursor.execute(query_base, params if params else None)

            filas = cursor.fetchall()
            datos = []
            for f in filas:
                if isinstance(f, dict):
                    datos.append([
                        f.get("id"),
                        f.get("calificacion_mano_obra", "MOI"),
                        f.get("operario", ""),
                        f.get("semana", ""),
                        f.get("horario") if "horario" in f else f.get("Horario", ""),
                        f.get("sector") if "sector" in f else f.get("Sector", ""),
                        f.get("planta") if "planta" in f else f.get("Planta", ""),
                    ])
                else:
                    fila_lst = list(f)
                    while len(fila_lst) < 7:
                        fila_lst.append("")
                    datos.append(fila_lst[:7])

            return columnas, datos
        except Exception as e:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()
            print(f"Error al consultar {nombre_tabla} en Supabase: {e}")
            raise
        finally:
            if cursor:
                cursor.close()

    def obtener_datos_deposito_mp_finde(self, filtro_columna=None, filtro_valor=None, semana_actual=None):
        return self._obtener_datos_tabla_finde_moi("depositomp_finde", filtro_columna, filtro_valor, semana_actual)

    def obtener_datos_deposito_pt_finde(self, filtro_columna=None, filtro_valor=None, semana_actual=None):
        return self._obtener_datos_tabla_finde_moi("depositopt_finde", filtro_columna, filtro_valor, semana_actual)

    def obtener_datos_analistas_calidad_finde(self, filtro_columna=None, filtro_valor=None, semana_actual=None):
        return self._obtener_datos_tabla_finde_moi("analistascalidad_finde", filtro_columna, filtro_valor, semana_actual)

    def obtener_datos_mecanicos_finde(self, filtro_columna=None, filtro_valor=None, semana_actual=None):
        return self._obtener_datos_tabla_finde_moi("mecanicos_finde", filtro_columna, filtro_valor, semana_actual)

    def obtener_datos_mecanicos(self, filtro_columna=None, filtro_valor=None, semana_actual=None):
        return self._obtener_datos_tabla_area_moi("mecanicos", filtro_columna, filtro_valor, semana_actual)

    def obtener_datos_analistas_calidad(self, filtro_columna=None, filtro_valor=None, semana_actual=None):
        return self._obtener_datos_tabla_area_moi("analistascalidad", filtro_columna, filtro_valor, semana_actual)

    def obtener_datos_deposito_mp(self, filtro_columna=None, filtro_valor=None, semana_actual=None):
        return self._obtener_datos_tabla_area_moi("depositomp", filtro_columna, filtro_valor, semana_actual)

    def obtener_datos_deposito_pt(self, filtro_columna=None, filtro_valor=None, semana_actual=None):
        return self._obtener_datos_tabla_area_moi("depositopt", filtro_columna, filtro_valor, semana_actual)

    def obtener_datos_finde(self, filtro_columna=None, filtro_valor=None, semana_actual=None, area=None):
        """Consulta modymoi_finde únicamente si el usuario es producción, admin o rrhh, filtrando por semana."""
        columnas = ["id", "id_operario", "operario", "semana", "dia", "horario", "sector", "planta"]
        if area and not (self._puede_ver_consolidado_total(area) or self._es_produccion(area)):
            return columnas, []

        semana_filtro = self._resolver_semana(semana_actual)
        cursor = None
        try:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()

            query_base = """
                SELECT 
                    f.id,
                    f.id_operario,
                    m.operario,
                    COALESCE(f.semana::text, '') AS semana,
                    COALESCE(f.dia::text, '') AS dia,
                    COALESCE(f.horario::text, '') AS horario,
                    COALESCE(f.sector::text, '') AS sector,
                    COALESCE(f.planta::text, '') AS planta
                FROM modymoi_finde f
                INNER JOIN modymoi m ON f.id_operario = m.id
                WHERE 1=1
            """
            params = []

            if semana_filtro:
                query_base += " AND f.semana::text = %s"
                params.append(semana_filtro)

            if filtro_columna and filtro_valor:
                query_base += f" AND f.{filtro_columna}::text ILIKE %s"
                params.append("%" + str(filtro_valor) + "%")

            query_base += " ORDER BY m.operario ASC, f.dia ASC"
            cursor.execute(query_base, params if params else None)

            filas = cursor.fetchall()

            datos = []
            for f in filas:
                if isinstance(f, dict):
                    datos.append([
                        f.get("id"),
                        f.get("id_operario"),
                        f.get("operario"),
                        f.get("semana"),
                        f.get("dia"),
                        f.get("horario"),
                        f.get("sector"),
                        f.get("planta")
                    ])
                else:
                    datos.append(list(f))

            return columnas, datos
        except Exception as e:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()
            print(f"Error al consultar fin de semana en Supabase: {e}")
            return columnas, []
        finally:
            if cursor:
                cursor.close()

    def _resolver_tabla_escritura(self, area=None, origen_tabla=None, vista=None):
        """Resuelve la tabla concreta para INSERT/UPDATE/DELETE según el área del usuario y la vista."""
        if self._es_rrhh(area):
            raise PermissionError("El área RRHH solo tiene permisos de lectura y exportación.")

        tabla_usuario = self._resolver_tabla_por_area(area)
        tabla_vista = self._resolver_tabla_desde_vista(vista)

        # Si NO es admin, forzamos estrictamente la tabla de su área (o su tabla finde correspondiente)
        if tabla_usuario != "ALL":
            tabla_finde_area = self.MAPA_BASE_A_FINDE.get(tabla_usuario)
            if tabla_vista and tabla_vista == tabla_finde_area:
                return tabla_finde_area
            return tabla_usuario

        # Si ES admin, priorizamos origen_tabla explícita
        if origen_tabla and str(origen_tabla).strip().lower() in self.TODAS_LAS_TABLAS:
            return str(origen_tabla).strip().lower()

        # Si ES admin y viene la vista seleccionada en el combo
        if tabla_vista:
            return tabla_vista

        return "modymoi"

    def agregar_registro(self, calificacion, operario, area=None, origen_tabla=None, vista=None):
        """Agrega un operario en la tabla correspondiente al área del usuario."""
        tabla = self._resolver_tabla_escritura(area=area, origen_tabla=origen_tabla, vista=vista)
        if tabla in self.TABLAS_FINDE_MOI:
            return False  # Las asignaciones de finde se cargan desde cada grilla de horarios

        cursor = None
        try:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()
            if tabla == "modymoi":
                cursor.execute(
                    """
                    INSERT INTO modymoi (calificacion_mano_obra, operario)
                    VALUES (%s, %s)
                    """,
                    (str(calificacion), str(operario))
                )
            else:
                cursor.execute(
                    f"""
                    INSERT INTO {tabla} (operario)
                    VALUES (%s)
                    """,
                    (str(operario),)
                )
            self.conexion_db.commit()
            return True
        except Exception as e:
            print(f"Error al agregar registro en {tabla} (Supabase): {e}")
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()
            return False
        finally:
            if cursor:
                cursor.close()

    def actualizar_registro(self, id_registro, calificacion, operario, area=None, origen_tabla=None, vista=None):
        """Actualiza el operario por ID en la tabla correspondiente al área del usuario."""
        tabla = self._resolver_tabla_escritura(area=area, origen_tabla=origen_tabla, vista=vista)
        cursor = None
        try:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()
            if tabla == "modymoi":
                cursor.execute(
                    """
                    UPDATE modymoi
                    SET calificacion_mano_obra = %s,
                        operario = %s
                    WHERE id = %s
                    """,
                    (str(calificacion), str(operario), int(id_registro))
                )
            else:
                cursor.execute(
                    f"""
                    UPDATE {tabla}
                    SET operario = %s
                    WHERE id = %s
                    """,
                    (str(operario), int(id_registro))
                )
            self.conexion_db.commit()
            return True
        except Exception as e:
            print(f"Error al actualizar registro en {tabla} (Supabase): {e}")
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()
            return False
        finally:
            if cursor:
                cursor.close()

    def contar_mano_de_obra(self, vista="Semana", semana_actual=None, area=None):
        """Cuenta MOD y MOI dinámicamente según el área del usuario, la vista y la semana."""
        cursor = None
        semana_filtro = self._resolver_semana(semana_actual)
        try:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()
            vista_norm = (vista or "Semana").strip().lower()
            tabla_usuario = self._resolver_tabla_por_area(area)
            tabla_vista = self._resolver_tabla_desde_vista(vista_norm)

            if vista_norm == "fin de semana" and (tabla_usuario in {"ALL", "modymoi"}):
                if semana_filtro:
                    cursor.execute("""
                        SELECT 
                            COUNT(CASE WHEN UPPER(TRIM(COALESCE(m.calificacion_mano_obra::text, ''))) = 'MOD' THEN 1 END),
                            COUNT(CASE WHEN UPPER(TRIM(COALESCE(m.calificacion_mano_obra::text, ''))) = 'MOI' THEN 1 END)
                        FROM modymoi_finde f
                        INNER JOIN modymoi m ON f.id_operario = m.id
                        WHERE f.semana::text = %s;
                    """, (semana_filtro,))
                else:
                    cursor.execute("""
                        SELECT 
                            COUNT(CASE WHEN UPPER(TRIM(COALESCE(m.calificacion_mano_obra::text, ''))) = 'MOD' THEN 1 END),
                            COUNT(CASE WHEN UPPER(TRIM(COALESCE(m.calificacion_mano_obra::text, ''))) = 'MOI' THEN 1 END)
                        FROM modymoi_finde f
                        INNER JOIN modymoi m ON f.id_operario = m.id;
                    """)
                res = cursor.fetchone()
                return (int(res[0] or 0), int(res[1] or 0)) if res else (0, 0)

            if tabla_usuario == "ALL":
                if tabla_vista:
                    tabla_contar = tabla_vista if tabla_vista in self.TABLAS_FINDE_MOI else self.MAPA_BASE_A_SEMANAL[tabla_vista]
                    if semana_filtro:
                        cursor.execute(f"SELECT COUNT(*) FROM {tabla_contar} WHERE semana::text = %s;", (semana_filtro,))
                    else:
                        cursor.execute(f"SELECT COUNT(*) FROM {tabla_contar};")
                    res = cursor.fetchone()
                    return (0, int(res[0] or 0) if res else 0)

                if semana_filtro:
                    cursor.execute("""
                        SELECT 
                            COUNT(CASE WHEN UPPER(TRIM(COALESCE(m.calificacion_mano_obra::text, ''))) = 'MOD' THEN 1 END),
                            COUNT(CASE WHEN UPPER(TRIM(COALESCE(m.calificacion_mano_obra::text, ''))) = 'MOI' THEN 1 END)
                        FROM modymoi_semanal s
                        INNER JOIN modymoi m ON s.operario_id = m.id
                        WHERE s.semana::text = %s;
                    """, (semana_filtro,))
                else:
                    cursor.execute("""
                        SELECT 
                            COUNT(CASE WHEN UPPER(TRIM(COALESCE(m.calificacion_mano_obra::text, ''))) = 'MOD' THEN 1 END),
                            COUNT(CASE WHEN UPPER(TRIM(COALESCE(m.calificacion_mano_obra::text, ''))) = 'MOI' THEN 1 END)
                        FROM modymoi_semanal s
                        INNER JOIN modymoi m ON s.operario_id = m.id;
                    """)
                res_prod = cursor.fetchone()
                mod_total = int(res_prod[0] or 0) if res_prod else 0
                moi_total = int(res_prod[1] or 0) if res_prod else 0
                return (mod_total, moi_total)

            if tabla_usuario != "modymoi":
                tabla_finde_area = self.MAPA_BASE_A_FINDE.get(tabla_usuario)
                if tabla_vista and tabla_vista == tabla_finde_area:
                    tabla_contar = tabla_finde_area
                else:
                    tabla_contar = self.MAPA_BASE_A_SEMANAL[tabla_usuario]
                if semana_filtro:
                    cursor.execute(f"SELECT COUNT(*) FROM {tabla_contar} WHERE semana::text = %s;", (semana_filtro,))
                else:
                    cursor.execute(f"SELECT COUNT(*) FROM {tabla_contar};")
                res = cursor.fetchone()
                total = int(res[0]) if res and res[0] else 0
                return (0, total)

            if semana_filtro:
                cursor.execute("""
                    SELECT 
                        COUNT(CASE WHEN UPPER(TRIM(COALESCE(m.calificacion_mano_obra::text, ''))) = 'MOD' THEN 1 END),
                        COUNT(CASE WHEN UPPER(TRIM(COALESCE(m.calificacion_mano_obra::text, ''))) = 'MOI' THEN 1 END)
                    FROM modymoi_semanal s
                    INNER JOIN modymoi m ON s.operario_id = m.id
                    WHERE s.semana::text = %s;
                """, (semana_filtro,))
            else:
                cursor.execute("""
                    SELECT 
                        COUNT(CASE WHEN UPPER(TRIM(COALESCE(m.calificacion_mano_obra::text, ''))) = 'MOD' THEN 1 END),
                        COUNT(CASE WHEN UPPER(TRIM(COALESCE(m.calificacion_mano_obra::text, ''))) = 'MOI' THEN 1 END)
                    FROM modymoi_semanal s
                    INNER JOIN modymoi m ON s.operario_id = m.id;
                """)
            res = cursor.fetchone()
            if res:
                return (int(res[0] or 0), int(res[1] or 0))
            return (0, 0)

        except Exception as e:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()
            print(f"Error contando mano de obra en Supabase (area={area}, vista={vista}): {e}")
            return (0, 0)
        finally:
            if cursor:
                cursor.close()

    def eliminar_registro(self, id_registro, area=None, origen_tabla=None, vista=None):
        """Elimina un registro por su ID en la tabla correspondiente al área del usuario."""
        tabla = self._resolver_tabla_escritura(area=area, origen_tabla=origen_tabla, vista=vista)
        cursor = None
        try:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()
            cursor.execute(
                f"""
                DELETE FROM {tabla} 
                WHERE id = %s
                """,
                (int(id_registro),)
            )
            self.conexion_db.commit()
            return True
        except Exception as e:
            print(f"Error al eliminar registro en {tabla} (Supabase): {e}")
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()
            return False
        finally:
            if cursor:
                cursor.close()

    def obtener_por_id(self, id_registro, area=None, origen_tabla=None, vista=None):
        """Obtiene un registro específico por ID desde la tabla correspondiente al área del usuario."""
        tabla = self._resolver_tabla_escritura(area=area, origen_tabla=origen_tabla, vista=vista)
        cursor = None
        try:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()

            cursor = self.conexion_db.cursor()
            if tabla == "modymoi":
                cursor.execute(
                    """
                    SELECT s.id, m.calificacion_mano_obra, m.operario, s.horario, s.sector, s.planta, s.semana 
                    FROM modymoi_semanal s
                    INNER JOIN modymoi m ON s.operario_id = m.id
                    WHERE s.id = %s
                    """,
                    (int(id_registro),)
                )
            elif tabla in self.TABLAS_FINDE_MOI:
                cursor.execute(
                    f"""
                    SELECT id, 'MOI' AS calificacion_mano_obra, operario, turno, sector, COALESCE(planta, sector), semana 
                    FROM {tabla} 
                    WHERE id = %s
                    """,
                    (int(id_registro),)
                )
            else:
                tabla_semanal = self.MAPA_BASE_A_SEMANAL[tabla]
                cursor.execute(
                    f"""
                    SELECT s.id, 'MOI' AS calificacion_mano_obra, b.operario, s.horario, s.sector, s.planta, s.semana 
                    FROM {tabla_semanal} s
                    INNER JOIN {tabla} b ON s.operario_id = b.id
                    WHERE s.id = %s
                    """,
                    (int(id_registro),)
                )
            row = cursor.fetchone()
            if not row:
                return None

            if isinstance(row, dict):
                row["origen_tabla"] = tabla
                return row

            return {
                "id": row[0],
                "calificacion_mano_obra": row[1],
                "operario": row[2],
                "horario": row[3],
                "sector": row[4],
                "planta": row[5],
                "semana": row[6],
                "origen_tabla": tabla
            }
        except Exception as e:
            if hasattr(self.conexion_db, 'rollback'):
                self.conexion_db.rollback()
            print(f"Error al obtener registro por ID en {tabla} (Supabase): {e}")
            return None
        finally:
            if cursor:
                cursor.close()


    def cerrar_conexion(self):
        if hasattr(self, 'conexion_db') and self.conexion_db:
            try:
                self.conexion_db.close()
            except Exception:
                pass