# Hchocomodelo.py
from datetime import date
from principalmodelo import modeloprincipal


def _a_tupla(row):
    """Convierte una fila a tupla, venga como tupla, dict o sqlite3.Row."""
    if row is None:
        return None
    if isinstance(row, dict):
        return tuple(row.values())
    return tuple(row)


def _filas(cursor):
    """fetchall() siempre como lista de tuplas."""
    return [_a_tupla(r) for r in cursor.fetchall()]


class Modelohchoco(modeloprincipal):

    def __init__(self, conexion=None):
        super().__init__()
        if conexion:
            self.conexion_db = conexion
        self.conexion = self.conexion_db

        self.operarios_dict = {}
        self.operarios_asignados = {}
        self._cache_modymoi = {}
        self._cache_turnos = None

    def _normalizar_semana_anio(self, semana, anio=None):
        anio_val = int(anio) if anio is not None else date.today().year
        if semana is None or str(semana).strip() == "":
            return None, anio_val
        try:
            return int(str(semana).strip()), anio_val
        except ValueError:
            return None, anio_val

    def _leer_modymoi_completo(self, semana=None, anio=None):
        """Lee el padrón modymoi unido con modymoi_semanal para la semana dada (con caché)."""
        sem_int, anio_int = self._normalizar_semana_anio(semana, anio)
        clave_cache = (sem_int, anio_int)
        if clave_cache in self._cache_modymoi:
            return self._cache_modymoi[clave_cache]

        cursor = self.conexion_db.cursor()
        if sem_int is not None:
            cursor.execute(
                """
                SELECT m.id, m.operario, s.horario, s.sector, s.planta, s.semana
                FROM modymoi m
                LEFT JOIN modymoi_semanal s
                  ON s.operario_id = m.id AND s.semana = %s AND s.anio = %s
                ORDER BY m.operario ASC
                """,
                (sem_int, anio_int),
            )
        else:
            cursor.execute(
                """
                SELECT m.id, m.operario, s.horario, s.sector, s.planta, s.semana
                FROM modymoi m
                LEFT JOIN modymoi_semanal s
                  ON s.operario_id = m.id
                ORDER BY m.operario ASC
                """
            )
        filas = _filas(cursor)
        self._cache_modymoi[clave_cache] = filas
        self.operarios_dict = {r[0]: r[1] for r in filas if r[1]}
        return filas

    def cargar_operarios(self):
        """Carga todos los operarios desde la base de datos"""
        self._leer_modymoi_completo()

    def obtener_operarios(self):
        """Devuelve todos los operarios cargados"""
        self._leer_modymoi_completo()
        return self.operarios_dict

    def obtener_sectores_chocolates(self):
        """Obtiene los sectores de producción de Chocolates filtrados por área"""
        cursor = self.conexion_db.cursor()
        try:
            cursor.execute(
                """
                SELECT nombre_sector, tipo_horario, requiere_dotacion, area
                FROM sectores
                WHERE LOWER(TRIM(planta)) IN ('chocolate', 'chocolates')
                  AND LOWER(TRIM(COALESCE(area, ''))) IN ('produccion', 'producción', 'chocolates', 'chocolate')
                ORDER BY id ASC
                """
            )
            filas = _filas(cursor) or []
            return [(r[0], r[1], r[2]) for r in filas]
        except Exception as e:
            print(f"Error al obtener sectores de chocolates: {e}")
            return []

    def obtener_turnos_por_tipo(self, tipo_horario):
        """Busca en la base de datos los turnos asociados al tipo de horario (con caché en memoria)"""
        if self._cache_turnos is None:
            self._cache_turnos = {}
            cursor = self.conexion_db.cursor()
            try:
                cursor.execute("SELECT tipo, horarios_definidos FROM tipohorario")
                for row in _filas(cursor):
                    if row[0] and row[1]:
                        clave = str(row[0]).upper().strip()
                        self._cache_turnos[clave] = [t.strip() for t in row[1].split(",")]
            except Exception as e:
                print(f"Error al obtener turnos por tipo: {e}")

        return self._cache_turnos.get(str(tipo_horario).upper().strip(), [])

    def obtener_dotacion_teorica(self, semana):
        """Obtiene la dotación teórica por sector y horario para Chocolates"""
        cursor = self.conexion_db.cursor()
        try:
            cursor.execute(
                """
                SELECT sector, rango_horario, cantidad_operarios
                FROM dotacion_teorica_horarios
                WHERE semana_inicio = %s AND LOWER(TRIM(planta)) IN ('chocolate', 'chocolates')
                """,
                (str(semana),),
            )
            resultados = {}
            for row in _filas(cursor):
                if len(row) == 4:
                    _, sector, rango, cantidad = row
                else:
                    sector, rango, cantidad = row[0], row[1], row[2]

                if sector not in resultados:
                    resultados[sector] = {}
                resultados[sector][rango] = cantidad
            return resultados
        except Exception as e:
            print(f"Error al obtener dotación teórica: {e}")
            return {}

    def obtener_operarios_asignados_en_otro_sector(self, semana, anio=None):
        """Devuelve IDs de operarios que ya tienen sector asignado en una semana"""
        sem_str = str(semana).strip()
        if sem_str in self.operarios_asignados:
            return self.operarios_asignados[sem_str]

        filas = self._leer_modymoi_completo(semana=semana, anio=anio)
        asignados = set(
            r[0]
            for r in filas
            if str(r[5] or "").strip() == sem_str
            and (r[1] or "").strip() != ""
            and (r[3] or "").strip() != ""
        )
        self.operarios_asignados[sem_str] = asignados
        return asignados

    def obtener_operarios_disponibles(self, semana=None, anio=None):
        """Devuelve todos los operarios que no están asignados ni a un Sector ni a una Planta en esa semana."""
        try:
            filas = self._leer_modymoi_completo(semana=semana, anio=anio)
            resultado = []
            vistas = set()
            for id_op, operario, _, sector, planta, _ in filas:
                if id_op in vistas:
                    continue
                op_str = (operario or "").strip()
                if not op_str:
                    continue
                sec_str = (sector or "").strip().lower()
                pla_str = (planta or "").strip().lower()
                if sec_str in ("", "null") and pla_str in ("", "null"):
                    resultado.append((id_op, operario))
                    vistas.add(id_op)
            return resultado
        except Exception as e:
            print(f"Error al obtener operarios disponibles: {e}")
            return []

    def obtener_datos_semana(self, semana, anio=None):
        """Devuelve los operarios asignados a Chocolates para la semana dada."""
        sem_str = str(semana).strip()
        filas = self._leer_modymoi_completo(semana=semana, anio=anio)
        resultado = []
        for id_op, operario, horario, sector, planta, sem_row in filas:
            if (
                str(sem_row or "").strip() == sem_str
                and (planta or "").strip().lower() in ("chocolates", "chocolate")
                and (sector or "").strip() != ""
            ):
                resultado.append((id_op, operario, horario, sector))
        return resultado

    def obtener_datos_semana_finde(self, semana):
        """Devuelve los registros que tengan datos cargados en sectorfinde para la semana elegida"""
        cursor = self.conexion_db.cursor()
        semana_str = str(semana).strip()

        cursor.execute(
            """
            SELECT id, operario, horariofinde, sectorfinde
            FROM modymoi
            WHERE semana = %s
              AND sectorfinde IS NOT NULL
              AND TRIM(sectorfinde) != ''
              AND operario IS NOT NULL
              AND TRIM(operario) != ''
            """,
            (semana_str,),
        )

        return _filas(cursor)

    def guardar_operario(self, id_val, operario, horario, sector, semana, hacer_commit=True, anio=None):
        """Inserta o actualiza la asignación semanal en modymoi_semanal sin pisar otras semanas."""
        sem_int, anio_int = self._normalizar_semana_anio(semana, anio)
        if sem_int is None:
            raise ValueError(f"Semana inválida: {semana}")

        cursor = self.conexion_db.cursor()
        cursor.execute(
            """
            INSERT INTO modymoi_semanal (operario_id, anio, semana, horario, sector, planta)
            VALUES (%s, %s, %s, %s, %s, 'Chocolates')
            ON CONFLICT (operario_id, anio, semana)
            DO UPDATE SET
                horario = EXCLUDED.horario,
                sector = EXCLUDED.sector,
                planta = EXCLUDED.planta,
                fecha_actualizacion = CURRENT_TIMESTAMP
            """,
            (int(id_val), anio_int, sem_int, horario, sector),
        )
        if hacer_commit:
            self.conexion_db.commit()

        self.operarios_dict[id_val] = operario
        self._cache_modymoi.clear()
        sem_str = str(sem_int)
        if sem_str in self.operarios_asignados:
            self.operarios_asignados[sem_str].add(id_val)

    def limpiar_operario(self, id_val, semana=None, anio=None, hacer_commit=True):
        """Elimina la asignación de un operario en modymoi_semanal para la semana dada."""
        sem_int, anio_int = self._normalizar_semana_anio(semana, anio)
        cursor = self.conexion_db.cursor()
        if sem_int is not None:
            cursor.execute(
                """
                DELETE FROM modymoi_semanal
                WHERE operario_id = %s AND semana = %s AND anio = %s
                """,
                (int(id_val), sem_int, anio_int),
            )
        else:
            cursor.execute(
                """
                DELETE FROM modymoi_semanal
                WHERE operario_id = %s
                """,
                (int(id_val),),
            )
        if hacer_commit:
            self.conexion_db.commit()

        self._cache_modymoi.clear()
        if sem_int is not None:
            sem_str = str(sem_int)
            if sem_str in self.operarios_asignados:
                self.operarios_asignados[sem_str].discard(id_val)
        else:
            for asignados in self.operarios_asignados.values():
                asignados.discard(id_val)

    def guardar_datos_semana(self, semana, registros_pantalla, anio=None):
        """Guarda toda la grilla semanal en modymoi_semanal en una única transacción (1 solo commit)."""
        sem_int, anio_int = self._normalizar_semana_anio(semana, anio)
        if sem_int is None:
            raise ValueError(f"Semana inválida: {semana}")

        cursor = self.conexion_db.cursor()
        cursor.execute(
            """
            SELECT operario_id
            FROM modymoi_semanal
            WHERE semana = %s AND anio = %s AND LOWER(TRIM(planta)) IN ('chocolates', 'chocolate')
            """,
            (sem_int, anio_int),
        )
        ids_previos_en_bd = set(row[0] for row in _filas(cursor))
        ids_actuales_en_pantalla = set(r[0] for r in registros_pantalla)
        ids_a_limpiar = ids_previos_en_bd - ids_actuales_en_pantalla

        for id_old in ids_a_limpiar:
            self.limpiar_operario(id_old, semana=sem_int, anio=anio_int, hacer_commit=False)

        for id_op, operario_nombre, turno, sector in registros_pantalla:
            self.guardar_operario(
                id_op,
                operario_nombre,
                turno,
                sector,
                sem_int,
                hacer_commit=False,
                anio=anio_int,
            )

        self.conexion_db.commit()


# Alias por retrocompatibilidad si la API llama a ModeloHChocoWeb
ModeloHChocoWeb = Modelohchoco