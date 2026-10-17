"""Seed idempotente de catalogos iniciales (paginas 3-7 y 11 del documento).

Crea los valores que la UI necesita para funcionar sin tener que
configurarlos a mano: tipos de culto, clases de Escuela Dominical, tipos
de cargo, catalogos genericos, permisos/roles y parametros.

Se puede correr las veces que sea: cada bloque verifica existencia antes
de insertar. Uso:

    .venv/Scripts/python -m scripts.seed
"""

from __future__ import annotations

import asyncio
from typing import Any

from sqlalchemy import func, select

from app.core.db import AsyncSessionLocal
from app.modules.asistencia.models import TipoCulto
from app.modules.cargos.models import TipoCargo
from app.modules.catalogos.models import CatalogoValor
from app.modules.escuela_dominical.models import ClaseEscuelaDominical
from app.modules.iam.models import Permiso, Rol
from app.modules.iam.service import PERMISOS_CATALOGO
from app.modules.parametros.models import Parametro

# ---------------------------------------------------------------------------
# Datos del documento de requerimientos
# ---------------------------------------------------------------------------

# Cultos oficiales (pag. 5): martes oracion, jueves doctrina, domingo
# ED manana + evangelistico tarde. Cena del Senor aparece en el reporte
# ilustrativo (pag. 8). dia_semana: 0=lunes ... 6=domingo.
TIPOS_CULTO: list[dict[str, Any]] = [
    {"nombre": "Oración", "clasificacion": "ordinario",
     "dia_semana_oficial": 1, "cuenta_para_membresia": True},
    {"nombre": "Doctrina", "clasificacion": "ordinario",
     "dia_semana_oficial": 3, "cuenta_para_membresia": True},
    {"nombre": "Escuela Dominical", "clasificacion": "ordinario",
     "dia_semana_oficial": 6, "cuenta_para_membresia": True},
    {"nombre": "Culto Evangelístico", "clasificacion": "ordinario",
     "dia_semana_oficial": 6, "cuenta_para_membresia": True},
    {"nombre": "Cena del Señor", "clasificacion": "ordinario",
     "dia_semana_oficial": None, "cuenta_para_membresia": True},
    {"nombre": "Sesión de Negocios", "clasificacion": "sesion_negocios",
     "dia_semana_oficial": None, "cuenta_para_membresia": False},
    {"nombre": "Culto de Sociedad", "clasificacion": "sociedad",
     "dia_semana_oficial": None, "cuenta_para_membresia": False},
    {"nombre": "Culto Especial", "clasificacion": "especial",
     "dia_semana_oficial": None, "cuenta_para_membresia": False},
]

# Lista de clases tal como aparece en el documento (pag. 6).
CLASES_ED = [
    "Niños", "Intermedios", "Adolescentes", "Jóvenes Menores", "Jóvenes Mayores",
    "Señoras 1", "Señoras 2", "Señoras 3", "Señoras 4",
    "Caballeros 1", "Caballeros 2", "Caballeros 3", "Caballeros 4",
    "Discipulado", "Prebautismo", "Liderazgo", "Evangelismo",
    "Clase Especial", "Clase Unida 8AM", "Clase Unida 9:30AM",
    "Clase Unida ED", "Estudio de Maestros", "Celebración", "Despedida de Año",
]

# Matriz de cargos (pag. 3-4): nombre -> tipo/grupo.
TIPOS_CARGO: list[tuple[str, str]] = [
    # Pastoral
    ("Pastor", "pastoral"),
    ("Pastor de Campos", "pastoral"),
    ("Misionero", "pastoral"),
    # Diaconía
    ("Diacono", "diaconia"),
    ("Diaconisa", "diaconia"),
    ("Secretaria", "diaconia"),
    ("Tesorero", "diaconia"),
    ("Coordinador de Escuela Dominical", "diaconia"),
    # Comisiones de trabajo (vigencia 2 años, se cortan al 31/dic)
    ("Planificación y Coordinación", "comisiones"),
    ("Finanzas", "comisiones"),
    ("Comisión Administrativa del Colegio", "comisiones"),
    ("Comité Cedros del Líbano", "comisiones"),
    ("Ancianos", "comisiones"),
    ("Comisión de Nómina", "comisiones"),
    # Sociedades
    ("Sociedad de Adolescentes", "sociedades"),
    ("Sociedad de Jóvenes", "sociedades"),
    ("Sociedad de Damas", "sociedades"),
    ("Sociedad de Caballeros", "sociedades"),
    ("Matrimonios", "sociedades"),
    # Maestros
    ("Maestros de Niños", "maestros"),
    ("Maestra de Damas", "maestros"),
    ("Maestros de Caballeros", "maestros"),
    ("Maestros de Juvenil", "maestros"),
    ("Maestros Nuevo Creyentes - Discipulado", "maestros"),
    ("Clase Especial", "maestros"),
    ("Club de Niños", "maestros"),
    # Ministerios (pag. 4)
    ("Colegio / Director", "ministerios"),
    ("Colegio / Personal administrativo", "ministerios"),
    ("Colegio / Docente", "ministerios"),
    ("Proyecto / Director", "ministerios"),
    ("Proyecto / Personal administrativo", "ministerios"),
    ("Proyecto / Docente", "ministerios"),
    # Equipo de apoyo
    ("Ujieres", "equipo_apoyo"),
    ("Coristas", "equipo_apoyo"),
    ("Director de Cultos", "equipo_apoyo"),
    ("Músicos", "equipo_apoyo"),
    ("Datashow", "equipo_apoyo"),
    ("Proyección", "equipo_apoyo"),
    ("Apoyo Oficina ED", "equipo_apoyo"),
    # Personal contratado
    ("Contador Administrativo", "personal_contratado"),
    ("Personal de Limpieza", "personal_contratado"),
    # Comisiones especiales
    ("Comisión de Espacios", "comisiones_especiales"),
    ("Comisión de Plan Estratégico", "comisiones_especiales"),
    ("Delegados CIEMBIN", "comisiones_especiales"),
]

# Catalogos genericos (tipo -> [(codigo, etiqueta), ...]).
CATALOGOS: dict[str, list[tuple[str, str]]] = {
    "tipo_comprobante": [
        ("diezmo", "Diezmo"),
        ("ofrenda", "Ofrenda"),
        ("ofrenda_misionera", "Ofrenda misionera"),
        ("donacion", "Donación"),
    ],
    "motivo_baja": [
        ("ausencia", "Ausencia prolongada"),
        ("traslado", "Traslado a otra iglesia"),
        ("fallecimiento", "Fallecimiento"),
        ("retiro", "Retiro voluntario"),
        ("otros", "Otros"),
    ],
    "motivo_justificacion": [
        ("estudio", "Estudio"),
        ("trabajo", "Trabajo"),
        ("enfermedad", "Enfermedad"),
        ("distancia", "Distancia"),
        ("viaje", "Viaje"),
        ("otros", "Otros motivos"),
    ],
    "forma_ingreso": [
        ("bautismo", "Bautismo"),
        ("carta_traslado", "Carta de traslado"),
        ("activacion", "Activación"),
    ],
    "estado_civil": [
        ("casado", "Casado/a"),
        ("soltero", "Soltero/a"),
        ("viudo", "Viudo/a"),
        ("divorciado", "Divorciado/a"),
        ("union_hecho", "Unión de hecho"),
    ],
    "parentesco": [(p, p.capitalize()) for p in [
        "papa", "mama", "conyuge", "hijo", "hija", "abuelo", "abuela",
        "nieto", "nieta", "hermano", "hermana", "sobrino", "sobrina",
        "primo", "prima", "tio", "tia",
    ]],
    # Romanos 12 + dones mencionados comunmente en la membresia.
    "don_espiritual": [
        ("profecia", "Profecía"),
        ("servicio", "Servicio"),
        ("ensenanza", "Enseñanza"),
        ("exhortacion", "Exhortación"),
        ("repartir", "Repartir"),
        ("presidir", "Presidir / Liderazgo"),
        ("misericordia", "Misericordia"),
        ("evangelismo", "Evangelismo"),
        ("pastorado", "Pastorado"),
        ("hospitalidad", "Hospitalidad"),
    ],
    "sociedad": [
        ("adolescentes", "Adolescentes"),
        ("jovenes", "Jóvenes"),
        ("damas", "Damas"),
        ("caballeros", "Caballeros"),
        ("matrimonios", "Matrimonios"),
    ],
}

PARAMETROS: list[tuple[str, dict[str, Any], str]] = [
    (
        "membresia.inasistencias_maximas",
        {"cantidad": 12},
        "Inasistencias consecutivas que llevan a membresía inactiva",
    ),
    (
        "membresia.porcentaje_minimo_activo",
        {"porcentaje": 50},
        "Porcentaje mínimo de cultos oficiales (3 meses) para membresía activa",
    ),
    (
        "membresia.edad_anciano",
        {"edad": 61},
        "Edad a partir de la cual un miembro es exento del porcentaje de asistencia",
    ),
    (
        "voz_voto.cultos_requeridos",
        {"dentro": 10, "fuera": 8},
        "Cultos requeridos el mes anterior según área de residencia",
    ),
]

# Roles del documento (pag. 2): nombre -> codigos de permiso.
TODOS = sorted(PERMISOS_CATALOGO)
SOLO_LECTURA = [c for c in TODOS if c.endswith(".ver")]

ROLES: dict[str, list[str]] = {
    "Superadministrador": TODOS,
    "Pastor": [c for c in TODOS if c != "iam.administrar"],
    "Secretario": [
        "personas.ver", "personas.editar", "membresia.ver", "membresia.editar",
        "asistencia.ver", "asistencia.registrar",
        "escuela_dominical.ver", "escuela_dominical.registrar",
        "justificaciones.ver", "justificaciones.editar",
        "registros.ver", "registros.editar", "beneficios.ver", "beneficios.editar",
        "comprobantes.ver", "comprobantes.emitir",
        "cargos.ver", "cargos.asignar", "voz_voto.ver",
        "campos.ver", "catalogos.ver", "parametros.ver",
        "reportes.ver", "documentos.exportar",
    ],
    "Líder de ministerio": [
        "personas.ver", "asistencia.ver", "asistencia.registrar",
        "catalogos.ver", "campos.ver",
    ],
    "Coordinador de Escuela Dominical": [
        "personas.ver", "escuela_dominical.ver", "escuela_dominical.registrar",
        "escuela_dominical.administrar", "justificaciones.ver", "catalogos.ver",
    ],
    "Consulta": SOLO_LECTURA,
}


# ---------------------------------------------------------------------------
# Helpers idempotentes
# ---------------------------------------------------------------------------


async def _existe(session: Any, model: Any, **filtros: Any) -> bool:
    stmt = select(func.count()).select_from(model).filter_by(**filtros)
    total = await session.scalar(stmt)
    return bool(total)


async def seed_tipos_culto(session: Any) -> int:
    creados = 0
    for datos in TIPOS_CULTO:
        if not await _existe(session, TipoCulto, nombre=datos["nombre"]):
            session.add(TipoCulto(**datos))
            creados += 1
    return creados


async def seed_clases_ed(session: Any) -> int:
    creados = 0
    for nombre in CLASES_ED:
        if not await _existe(session, ClaseEscuelaDominical, nombre=nombre):
            session.add(ClaseEscuelaDominical(nombre=nombre))
            creados += 1
    return creados


async def seed_tipos_cargo(session: Any) -> int:
    creados = 0
    for nombre, tipo in TIPOS_CARGO:
        if not await _existe(session, TipoCargo, nombre=nombre):
            session.add(TipoCargo(nombre=nombre, tipo=tipo))
            creados += 1
    return creados


async def seed_catalogos(session: Any) -> int:
    creados = 0
    for tipo, valores in CATALOGOS.items():
        for orden, (codigo, etiqueta) in enumerate(valores):
            if not await _existe(session, CatalogoValor, tipo=tipo, codigo=codigo):
                session.add(
                    CatalogoValor(tipo=tipo, codigo=codigo, etiqueta=etiqueta, orden=orden)
                )
                creados += 1
    return creados


async def seed_parametros(session: Any) -> int:
    creados = 0
    for clave, valor, descripcion in PARAMETROS:
        if not await _existe(session, Parametro, clave=clave):
            session.add(Parametro(clave=clave, valor=valor, descripcion=descripcion))
            creados += 1
    return creados


async def seed_permisos_y_roles(session: Any) -> int:
    creados = 0
    # Permisos del catalogo.
    result = await session.execute(select(Permiso))
    permisos = {p.codigo: p for p in result.scalars().all()}
    for codigo, descripcion in PERMISOS_CATALOGO.items():
        if codigo not in permisos:
            permisos[codigo] = Permiso(codigo=codigo, descripcion=descripcion)
            session.add(permisos[codigo])
            creados += 1
    await session.flush()

    # Roles con su set de permisos (no pisa roles ya existentes).
    result = await session.execute(select(Rol))
    roles = {r.nombre: r for r in result.scalars().all()}
    for nombre, codigos in ROLES.items():
        if nombre not in roles:
            session.add(Rol(nombre=nombre, permisos=[permisos[c] for c in codigos]))
            creados += 1
    return creados


async def main() -> None:
    async with AsyncSessionLocal() as session:
        resumen = {
            "tipos_culto": await seed_tipos_culto(session),
            "clases_ed": await seed_clases_ed(session),
            "tipos_cargo": await seed_tipos_cargo(session),
            "catalogos": await seed_catalogos(session),
            "parametros": await seed_parametros(session),
            "permisos_y_roles": await seed_permisos_y_roles(session),
        }
        await session.commit()

    for seccion, creados in resumen.items():
        print(f"{seccion}: {creados} nuevos")
    if not any(resumen.values()):
        print("Nada que hacer: el seed ya estaba aplicado.")


if __name__ == "__main__":
    asyncio.run(main())
