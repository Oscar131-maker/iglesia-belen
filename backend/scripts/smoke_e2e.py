"""Smoke test end-to-end del API.

Uso:
    .venv/Scripts/python.exe -m scripts.smoke_e2e

Espera el servidor en http://127.0.0.1:8000. Crea datos de prueba
prefijados "SMOKE" para no confundirlos con datos reales; reporta
OK/FAIL por endpoint y resume al final.
"""

from __future__ import annotations

import base64
import io
import sys

import httpx

BASE = "http://127.0.0.1:8000/api/v1"
ADMIN_EMAIL = "admin@iglesiabelen.org"
ADMIN_PASSWORD = "Admin123!"  # noqa: S105 - credencial local de desarrollo

resultados: list[tuple[str, bool, str]] = []


def check(nombre: str, ok: bool, detalle: object = "") -> None:
    resultados.append((nombre, ok, str(detalle)))
    marca = "OK " if ok else "FAIL"
    print(f"[{marca}] {nombre} {detalle}")


def main() -> int:
    client = httpx.Client(base_url=BASE, timeout=30)

    # ---- Auth ----
    r = client.post("/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    check("auth/login", r.status_code == 200, f"status={r.status_code}")
    if r.status_code != 200:
        print("No se pudo autenticar; abortando.")
        return 1
    client.headers["Authorization"] = f"Bearer {r.json()['access_token']}"

    r = client.get("/auth/me")
    check("auth/me", r.status_code == 200, r.json().get("email", ""))

    # ---- Personas ----
    miembro = client.post("/personas", json={
        "nombres": "SMOKE Juan", "apellidos": "Pérez Test",
        "es_miembro": True, "sexo": "varon", "estado_civil": "casado",
        "fecha_nacimiento": "1980-05-10", "fecha_ingreso": "2020-01-01",
        "forma_ingreso": "bautismo", "area": "dentro",
    })
    check("POST /personas (miembro)", miembro.status_code == 201, miembro.status_code)
    pid = miembro.json().get("id")
    check("codigo_miembro asignado", miembro.json().get("codigo_miembro") is not None,
          f"#{miembro.json().get('codigo_miembro')}")

    visita = client.post("/personas", json={
        "nombres": "SMOKE María", "apellidos": "Visita Test",
        "es_miembro": False, "sexo": "mujer", "fecha_nacimiento": "1995-03-15",
    })
    check("POST /personas (visita)", visita.status_code == 201, visita.status_code)
    vid = visita.json().get("id")

    r = client.put(f"/personas/{pid}", json={"telefono": "8888-0000", "barrio": "San Judas"})
    check("PUT /personas/{id}", r.status_code == 200)

    r = client.get("/personas", params={"es_miembro": True})
    check("GET /personas", r.status_code == 200 and "items" in r.json(),
          f"total={r.json().get('total')}")

    r = client.get("/personas/buscar", params={"q": "SMOKE Juan"})
    check("GET /personas/buscar", r.status_code == 200 and len(r.json()) > 0)

    r = client.post(f"/personas/{pid}/familia", json={"familiar_id": vid, "parentesco": "primo"})
    check("POST /personas/{id}/familia", r.status_code == 201, r.status_code)
    fam = client.get(f"/personas/{pid}/familia")
    check("GET /personas/{id}/familia", fam.status_code == 200 and len(fam.json()) > 0)

    png = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
    )
    r = client.post(f"/personas/{pid}/foto",
                    files={"archivo": ("test.png", io.BytesIO(png), "image/png")})
    check("POST /personas/{id}/foto", r.status_code == 200, r.status_code)
    r = client.get(f"/personas/{pid}/foto")
    check("GET /personas/{id}/foto", r.status_code == 200,
          f"{r.status_code} {r.headers.get('content-type','')}")

    # ---- Catálogos / parámetros / campos ----
    r = client.get("/catalogos/tipo_comprobante")
    check("GET /catalogos/{tipo}", r.status_code == 200, f"valores={len(r.json())}")
    r = client.get("/parametros")
    check("GET /parametros", r.status_code == 200, f"params={len(r.json())}")
    r = client.get("/parametros/membresia.inasistencias_maximas")
    check("GET /parametros/{clave}", r.status_code == 200, r.text[:80])
    r = client.get("/campos")
    check("GET /campos", r.status_code == 200, f"campos={len(r.json())}")

    # ---- Asistencia ----
    tipos = client.get("/asistencia/tipos-culto").json()
    check("GET /asistencia/tipos-culto", len(tipos) > 0, f"tipos={len(tipos)}")
    tipo_oracion = next((t for t in tipos if t["nombre"] == "Oración"), tipos[0])

    culto = client.post("/asistencia/cultos", json={
        "tipo_culto_id": tipo_oracion["id"], "fecha": "2026-10-13",
        "observaciones": "SMOKE",
    })
    check("POST /asistencia/cultos", culto.status_code == 201,
          f"{culto.status_code} {culto.text[:120]}")
    culto_id = culto.json().get("id")

    r = client.post("/asistencia/registros", json={"culto_id": culto_id, "persona_id": pid})
    check("POST /asistencia/registros", r.status_code == 201, f"{r.status_code} {r.text[:120]}")
    reg_id = r.json().get("id")
    num_comp = r.json().get("numero_comprobante")
    check("numero_comprobante asignado", num_comp is not None, f"#{num_comp}")

    r = client.post("/asistencia/registros", json={
        "culto_id": culto_id, "nombres_nuevo": "SMOKE Pedro", "apellidos_nuevo": "Nuevo Test",
    })
    check("POST /asistencia (nombre nuevo)", r.status_code == 201,
          f"{r.status_code} {r.text[:120]}")

    r = client.get("/asistencia/registros", params={"persona_id": pid})
    check("GET /asistencia/registros?persona_id", r.status_code == 200 and len(r.json()) > 0)

    r = client.get("/asistencia/nombres")
    check("GET /asistencia/nombres", r.status_code == 200, f"nombres={len(r.json())}")

    r = client.get("/asistencia/registros/exportar")
    check("GET /asistencia/exportar XLSX",
          r.status_code == 200 and "spreadsheet" in r.headers.get("content-type", ""),
          r.status_code)

    r = client.get(f"/asistencia/comprobantes/{num_comp}/pdf")
    check("GET /asistencia/comprobante PDF",
          r.status_code == 200 and "pdf" in r.headers.get("content-type", ""), r.status_code)

    r = client.delete(f"/asistencia/registros/{reg_id}")
    check("DELETE /asistencia/registros/{id}", r.status_code == 204, r.status_code)
    client.post("/asistencia/registros", json={"culto_id": culto_id, "persona_id": pid})

    # ---- Escuela Dominical ----
    clases = client.get("/escuela-dominical/clases").json()
    check("GET /escuela-dominical/clases", len(clases) > 0, f"clases={len(clases)}")

    ed = client.post("/escuela-dominical/registros", json={
        "fecha": "2026-10-18", "tiempo": "8AM", "clase_id": clases[0]["id"],
        "persona_id": pid, "capitulos_leidos": 3, "biblia": True,
        "personas_evangelizadas": 1,
    })
    check("POST /escuela-dominical/registros", ed.status_code == 201,
          f"{ed.status_code} {ed.text[:120]}")
    reg_ed = client.get("/escuela-dominical/registros", params={"persona_id": pid})
    check("GET /escuela-dominical/registros", reg_ed.status_code == 200 and len(reg_ed.json()) > 0)
    xlsx = client.get("/escuela-dominical/registros/exportar")
    check("GET /escuela-dominical/exportar", xlsx.status_code == 200, xlsx.status_code)

    # ---- Membresía ----
    est = client.get(f"/membresia/{pid}")
    check("GET /membresia/{id} estado", est.status_code == 200, est.json().get("estado", "?"))
    r = client.post(f"/membresia/{pid}/recalcular")
    check("POST /membresia/{id}/recalcular", r.status_code == 200, r.status_code)
    r = client.post(f"/membresia/{pid}/baja", json={"motivo": "traslado"})
    check("POST /membresia/{id}/baja", r.status_code == 200, f"{r.status_code} {r.text[:120]}")
    r = client.post(f"/membresia/{pid}/activar")
    check("POST /membresia/{id}/activar", r.status_code == 200, f"{r.status_code} {r.text[:120]}")
    hist = client.get(f"/membresia/{pid}/historial")
    check("GET /membresia/historial", hist.status_code == 200 and len(hist.json()) >= 2,
          f"eventos={len(hist.json())}")
    pdf = client.get(f"/membresia/{pid}/constancia")
    check("GET /membresia/constancia",
          pdf.status_code == 200 and "pdf" in pdf.headers.get("content-type", ""),
          pdf.status_code)
    carta = client.get(f"/membresia/{pid}/carta-traslado")
    check("GET /membresia/carta-traslado", carta.status_code == 200, carta.status_code)

    # ---- Justificaciones ----
    just = client.post("/justificaciones", json={
        "persona_id": pid, "fecha_notificacion": "2026-10-08",
        "fecha_desde": "2026-10-01", "fecha_hasta": "2026-10-07",
        "motivo": "viaje", "comentarios": "SMOKE",
    })
    check("POST /justificaciones", just.status_code == 201,
          f"{just.status_code} {just.text[:120]}")
    jid = just.json().get("id")
    r = client.get("/justificaciones", params={"persona_id": pid})
    check("GET /justificaciones", r.status_code == 200 and len(r.json()) > 0)
    if jid:
        check("DELETE /justificaciones", client.delete(f"/justificaciones/{jid}").status_code == 204)

    # ---- Cargos ----
    tipos_cargo = client.get("/cargos/tipos").json()
    check("GET /cargos/tipos", len(tipos_cargo) > 0, f"tipos={len(tipos_cargo)}")
    tipo_pastor = next((t for t in tipos_cargo if "Pastor" in t["nombre"]), tipos_cargo[0])
    asig = client.post("/cargos", json={
        "persona_id": pid, "tipo_cargo_id": tipo_pastor["id"],
        "fecha_inicio": "2026-01-01", "observaciones": "SMOKE",
    })
    check("POST /cargos", asig.status_code == 201,
          f"{asig.status_code} {asig.text[:120]}")
    aid = asig.json().get("id")
    if aid:
        fin = client.post(f"/cargos/{aid}/finalizar",
                          json={"fecha_fin": "2026-10-17", "motivo_finalizacion": "fin_periodo"})
        check("POST /cargos/{id}/finalizar", fin.status_code == 200,
              f"{fin.status_code} {fin.text[:120]}")

    # ---- Beneficios ----
    ben = client.post("/beneficios", json={
        "persona_id": pid, "categoria": "colegio", "tipo": "beca",
        "porcentaje": "50.00", "monto_total": "12000.00",
        "beneficiarios": "SMOKE Hijo Test", "fecha_inicio": "2026-02-01",
    })
    check("POST /beneficios", ben.status_code == 201, f"{ben.status_code} {ben.text[:120]}")
    r = client.get("/beneficios", params={"persona_id": pid})
    check("GET /beneficios", r.status_code == 200 and len(r.json()) > 0)

    # ---- Registros varios ----
    reg = client.post("/registros-varios", json={
        "tipo": "bautismo", "fecha": "2020-06-15", "persona_id": pid,
        "detalle": {"lugar": "Iglesia Belén"}, "observaciones": "SMOKE",
    })
    check("POST /registros-varios", reg.status_code == 201, f"{reg.status_code} {reg.text[:120]}")
    r = client.get("/registros-varios", params={"tipo": "bautismo"})
    check("GET /registros-varios", r.status_code == 200 and len(r.json()) > 0)
    r = client.get("/registros-varios", params={"persona_id": pid})
    check("GET /registros-varios?persona_id", r.status_code == 200)

    # ---- Voz y voto ----
    ses = client.post("/sesiones", json={
        "fecha": "2026-10-25", "descripcion": "Sesión ordinaria SMOKE",
    })
    check("POST /sesiones", ses.status_code == 201, f"{ses.status_code} {ses.text[:120]}")
    sid = ses.json().get("id")
    if sid:
        ev = client.get(f"/sesiones/{sid}/evaluacion")
        check("GET /sesiones/{id}/evaluacion", ev.status_code == 200,
              f"evaluados={ev.json().get('total_evaluados')}")
        fila = next((e for e in ev.json().get("evaluacion", []) if e["persona_id"] == pid), None)
        check("evaluacion incluye motivo", fila is not None and "motivo" in fila,
              fila and f"{fila['tiene_voz_voto']}:{fila['motivo'][:40]}" or "sin fila")
        cerrar = client.post(f"/sesiones/{sid}/cerrar")
        check("POST /sesiones/{id}/cerrar", cerrar.status_code == 200,
              f"{cerrar.status_code} {cerrar.text[:120]}")

    # ---- Reportes ----
    dash = client.get("/reportes/dashboard")
    check("GET /reportes/dashboard", dash.status_code == 200,
          f"miembros={dash.json().get('totales', {}).get('miembros')}")
    mat = client.get("/reportes/asistencia-membresia", params={"anio": 2026, "mes": 10})
    check("GET /reportes/asistencia-membresia", mat.status_code == 200,
          f"filas={len(mat.json().get('filas', []))}")
    an = client.get("/reportes/asistencia-membresia-anual", params={"anio": 2026})
    check("GET /reportes/asistencia-membresia-anual", an.status_code == 200)
    lid = client.get("/reportes/asistencia-liderazgo", params={"anio": 2026, "mes": 10})
    check("GET /reportes/asistencia-liderazgo", lid.status_code == 200,
          f"filas={len(lid.json().get('filas', []))}")
    al = client.get("/reportes/alertas", params={"semanas": 4})
    check("GET /reportes/alertas", al.status_code == 200, f"total={al.json().get('total')}")
    mem = client.get("/reportes/membresia")
    check("GET /reportes/membresia", mem.status_code == 200, f"total={mem.json().get('total')}")
    vis = client.get("/reportes/visitantes", params={"desde": "2026-01-01", "hasta": "2026-12-31"})
    check("GET /reportes/visitantes", vis.status_code == 200)

    # ---- IAM ----
    check("GET /usuarios", client.get("/usuarios").status_code == 200)
    check("GET /roles", client.get("/roles").status_code == 200)
    perms = client.get("/permisos")
    check("GET /permisos", perms.status_code == 200, f"permisos={len(perms.json())}")
    aud = client.get("/auditoria", params={"limit": 50})
    check("GET /auditoria", aud.status_code == 200, f"entradas={len(aud.json())}")

    usr = client.post("/usuarios", json={
        "email": "smoke.test@iglesiabelen.org", "password": "Smoke123!",
        "nombre_completo": "SMOKE Usuario Test",
    })
    check("POST /usuarios", usr.status_code == 201, f"{usr.status_code} {usr.text[:120]}")
    uid = usr.json().get("id")
    if uid:
        upd = client.put(f"/usuarios/{uid}", json={"activo": False})
        check("PUT /usuarios (desactivar)", upd.status_code == 200, upd.status_code)

    # ---- Documentos (requiere Celery + Redis) ----
    exp = client.get("/exportar/personas", params={"formato": "xlsx"})
    check("GET /exportar/{reporte}", exp.status_code == 202,
          f"{exp.status_code} {exp.text[:120]}")
    if exp.status_code == 202:
        job_id = exp.json()["job_id"]
        job = client.get(f"/jobs/{job_id}")
        check("GET /jobs/{id}", job.status_code == 200,
              f"estado={job.json().get('status')}")

    # ---- Resumen ----
    fallos = [r for r in resultados if not r[1]]
    print(f"\n{'=' * 60}")
    print(f"TOTAL: {len(resultados)} checks | OK: {len(resultados) - len(fallos)} | FAIL: {len(fallos)}")
    if fallos:
        print("\nFallos:")
        for n, _, d in fallos:
            print(f"  - {n} {d}")
    return 0 if not fallos else 1


if __name__ == "__main__":
    sys.exit(main())
