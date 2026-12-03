"""Ejecución, evaluación y presentación de cada caso del CU-01."""

import time
from datetime import datetime

from selenium_tests import configuracion, datos_prueba, funciones

SEPARADOR = "=" * 40


def _evaluar(caso, respuesta, usuario_antes, usuario_despues):
    """Compara la respuesta de la aplicación con lo esperado por la planilla."""
    problemas = []
    es_duplicado = caso["correo"] == datos_prueba.CORREO_PREVIO

    if usuario_antes is not None and not es_duplicado:
        problemas.append("el correo ya estaba registrado antes del caso")

    if caso["debe_aceptarse"]:
        if respuesta["tipo"] != "exito":
            problemas.append("no se mostró el mensaje de éxito")
        elif respuesta["texto"] != datos_prueba.MENSAJE_EXITO:
            problemas.append(
                f"mensaje de éxito inesperado: {respuesta['texto']!r}"
            )

        if (
            usuario_despues is None
            or usuario_antes is not None
            and usuario_despues.pk == usuario_antes.pk
        ):
            problemas.append("no se creó un usuario nuevo en la base de datos")
        else:
            if usuario_despues.nombre_completo != caso["nombre"]:
                problemas.append(
                    f"nombre guardado incorrecto: {usuario_despues.nombre_completo!r}"
                )
            if usuario_despues.rol != "usuario":
                problemas.append(f"rol incorrecto: {usuario_despues.rol!r}")
    else:
        if respuesta["tipo"] != "error":
            problemas.append("no se mostró el mensaje de error")
        else:
            errores = funciones.parsear_errores(respuesta["texto"])
            if not errores:
                problemas.append("el mensaje de error no identifica ningún campo")
            for campo in caso["campos_error"]:
                if campo not in errores:
                    problemas.append(f"falta el error correspondiente a {campo}")
            for campo in caso["campos_sin_error"]:
                if campo in errores:
                    problemas.append(f"se informó un error inesperado en {campo}")

        if es_duplicado:
            if (
                usuario_antes is None
                or usuario_despues is None
                or usuario_despues.pk != usuario_antes.pk
            ):
                problemas.append("no se conservó la cuenta previa sin duplicarla")
        elif usuario_despues is not None:
            problemas.append("se creó un usuario con datos inválidos")

    return problemas


def _resultado(
    caso,
    correo,
    estado,
    esperado,
    obtenido,
    detalle,
    creado_en_bd=None,
    respuesta_ui_s=None,
    duracion_s=None,
):
    contrasena = caso["password"]
    return {
        "id": caso["id"],
        "titulo": caso["titulo"],
        "tecnica": caso["tecnica"],
        "estado": estado,
        "esperado": esperado,
        "obtenido": obtenido,
        "detalle": detalle,
        "debe_aceptarse": caso["debe_aceptarse"],
        "duplicado": caso["correo"] == datos_prueba.CORREO_PREVIO,
        "creado_en_bd": creado_en_bd,
        "duracion_s": duracion_s,
        "respuesta_ui_s": respuesta_ui_s,
        "datos": {
            "nombre": caso["nombre"],
            "correo": correo,
            "contrasena": "********",
            "longitud": len(contrasena),
        },
    }


def ejecutar_caso(navegador, caso, sufijo):
    """Ejecuta un caso en el navegador y devuelve su resultado."""
    correo = caso["correo"]
    if caso["debe_aceptarse"]:
        correo = datos_prueba.agregar_sufijo(correo, sufijo)

    if caso["debe_aceptarse"]:
        esperado = datos_prueba.MENSAJE_EXITO
    else:
        esperado = "Rechazo del registro; errores en: " + ", ".join(
            caso["campos_error"]
        )

    usuario_antes = funciones.obtener_usuario(correo)
    funciones.completar_formulario(
        navegador, caso["nombre"], correo, caso["password"]
    )
    t_clic = funciones.enviar_formulario(navegador)
    respuesta = funciones.esperar_respuesta(navegador)
    respuesta_ui_s = round(time.perf_counter() - t_clic, 3)
    usuario_despues = funciones.obtener_usuario(correo)

    problemas = _evaluar(caso, respuesta, usuario_antes, usuario_despues)
    estado = "APROBADO" if not problemas else "RECHAZADO"

    es_duplicado = caso["correo"] == datos_prueba.CORREO_PREVIO
    if es_duplicado:
        creado_en_bd = usuario_antes is None and usuario_despues is not None
    elif caso["debe_aceptarse"]:
        creado_en_bd = usuario_despues is not None and (
            usuario_antes is None or usuario_despues.pk != usuario_antes.pk
        )
    else:
        creado_en_bd = usuario_despues is not None

    if es_duplicado:
        conservada = (
            usuario_antes is not None
            and usuario_despues is not None
            and usuario_despues.pk == usuario_antes.pk
        )
        detalle = (
            "Cuenta previa conservada sin duplicados: "
            f"{'sí' if conservada else 'no'}."
        )
    else:
        creado = "sí" if usuario_despues is not None else "no"
        detalle = f"Usuario en la BD después del caso: {creado}."
    if problemas:
        detalle += " " + "; ".join(problemas) + "."

    return _resultado(
        caso,
        correo,
        estado,
        esperado,
        respuesta["texto"],
        detalle,
        creado_en_bd=creado_en_bd,
        respuesta_ui_s=respuesta_ui_s,
    )


def resultado_error(caso, error, sufijo):
    """Representa un fallo técnico que impidió completar el caso."""
    correo = caso["correo"]
    if caso["debe_aceptarse"]:
        correo = datos_prueba.agregar_sufijo(correo, sufijo)
    return _resultado(
        caso,
        correo,
        "ERROR DE EJECUCIÓN",
        "No aplica: falló la ejecución del caso.",
        f"{type(error).__name__}: {error}",
        "No fue posible completar la prueba; revise el servidor y el navegador.",
    )


def _texto_resultado(resultado):
    datos = resultado["datos"]
    contrasena = (
        f"{datos['contrasena']} (longitud: {datos['longitud']})"
        if datos["longitud"]
        else "******** (vacía)"
    )
    lineas = [
        SEPARADOR,
        f"{resultado['id']}: {resultado['titulo'].upper()}",
        f"Técnica: {resultado['tecnica']}",
        SEPARADOR,
        "",
        "Datos ingresados:",
        f"Nombre: {datos['nombre'] or '(vacío)'}",
        f"Correo: {datos['correo'] or '(vacío)'}",
        f"Contraseña: {contrasena}",
        "",
        f"Resultado esperado: {resultado['esperado']}",
        f"Resultado obtenido: {resultado['obtenido']}",
        "",
        f"Detalle: {resultado['detalle']}",
        "",
        f"Estado: {resultado['estado']}",
    ]
    if resultado.get("duracion_s") is not None:
        lineas.append(
            "Duración total del caso (navegador y verificación en BD): "
            f"{resultado['duracion_s']:.2f} s"
        )
    if resultado.get("respuesta_ui_s") is not None:
        lineas.append(
            "Tiempo desde el clic hasta el mensaje visible: "
            f"{resultado['respuesta_ui_s']:.2f} s "
            "(incluye red, servidor y render; no es el tiempo de "
            "respuesta puro del servidor)"
        )
    lineas.append(SEPARADOR)
    return "\n".join(lineas)


def mostrar_resultado(resultado):
    """Muestra en consola el informe de un caso."""
    print("\n" + _texto_resultado(resultado))


def _lineas_duracion(resultados, duracion_total_s):
    """Métricas de tiempo de la batería y de cada caso."""
    duraciones = [
        r["duracion_s"] for r in resultados if r.get("duracion_s") is not None
    ]
    if duracion_total_s is None and not duraciones:
        return []

    lineas = ["", "DURACIÓN DE LA EJECUCIÓN"]
    if duracion_total_s is not None:
        lineas.append(
            f"Duración total de la batería (incluye el navegador): "
            f"{duracion_total_s:.2f} s"
        )
    if duraciones:
        suma = sum(duraciones)
        lineas.append(
            f"Suma de duraciones por caso: {suma:.2f} s | "
            f"Media por caso: {suma / len(duraciones):.2f} s"
        )
        lineas.append(
            "Nota: medidas de ejecución de Selenium (navegación y "
            "verificación en BD); no equivalen al tiempo de respuesta "
            "puro de la aplicación."
        )
    return lineas


def _lineas_bd(resultados, conteo_antes, conteo_despues):
    """Conteos de casos y estado de la BD antes y después de la batería."""
    if not conteo_antes or not conteo_despues:
        return []

    creados = sum(r["creado_en_bd"] is True for r in resultados)
    rechazos = sum(
        r["debe_aceptarse"] is False
        and not r["duplicado"]
        and r["estado"] != "ERROR DE EJECUCIÓN"
        for r in resultados
    )
    duplicados = sum(
        r["duplicado"] and r["estado"] == "APROBADO" for r in resultados
    )
    sin_verificar = sum(r["creado_en_bd"] is None for r in resultados)
    variacion = conteo_despues["total"] - conteo_antes["total"]

    lineas = [
        "",
        "IMPACTO EN LA BASE DE DATOS",
        f"Usuarios creados en la BD: {creados}",
        f"Registros rechazados por validación: {rechazos}",
        f"Duplicados conservados sin crear usuario: {duplicados}",
        f"Casos sin verificar en la BD (error de ejecución): {sin_verificar}",
        f"Usuarios antes: {conteo_antes['total']} "
        f"(administrador: {conteo_antes['administrador']}, "
        f"usuario: {conteo_antes['usuario']})",
        f"Usuarios después: {conteo_despues['total']} "
        f"(administrador: {conteo_despues['administrador']}, "
        f"usuario: {conteo_despues['usuario']})",
        f"Variación neta de usuarios: {'+' if variacion >= 0 else ''}"
        f"{variacion}",
    ]
    if creados != variacion:
        lineas.append(
            f"AVISO: usuarios creados ({creados}) no coinciden con la "
            f"variación neta ({variacion}); revise si otra escritura "
            f"afectó a la BD durante la batería."
        )
    return lineas


def _texto_resumen(
    resultados,
    duracion_total_s=None,
    conteo_antes=None,
    conteo_despues=None,
):
    aprobados = sum(r["estado"] == "APROBADO" for r in resultados)
    rechazados = sum(r["estado"] == "RECHAZADO" for r in resultados)
    errores = sum(r["estado"] == "ERROR DE EJECUCIÓN" for r in resultados)
    total = len(resultados)
    porcentaje = round(aprobados / total * 100) if total else 0

    lineas = [
        "",
        SEPARADOR,
        "RESUMEN DE PRUEBAS",
        SEPARADOR,
        "",
        f"Total de casos: {total}",
        f"Aprobados: {aprobados}",
        f"Rechazados: {rechazados}",
        f"Errores de ejecución: {errores}",
        "",
        f"Porcentaje de aprobación: {porcentaje} %",
    ]
    lineas.extend(_lineas_duracion(resultados, duracion_total_s))
    lineas.extend(_lineas_bd(resultados, conteo_antes, conteo_despues))
    lineas.extend(["", SEPARADOR])
    return "\n".join(lineas)


def mostrar_resumen(resultados, **datos_ejecucion):
    """Muestra en consola el resumen general de la ejecución."""
    print(_texto_resumen(resultados, **datos_ejecucion))


def guardar_informe(resultados, sufijo, **datos_ejecucion):
    """Guarda el historial de ejecución sin incluir contraseñas reales."""
    configuracion.RAIZ_RESULTADOS.mkdir(parents=True, exist_ok=True)
    ruta = configuracion.RAIZ_RESULTADOS / f"ejecucion_{sufijo}.txt"
    encabezado = "\n".join(
        [
            "INFORME DE EJECUCIÓN - CU-01 REGISTRO DE USUARIOS",
            f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"URL del formulario: {configuracion.URL_REGISTRO}",
            f"Identificador de ejecución: {sufijo}",
            "",
        ]
    )
    bloques = "\n\n".join(_texto_resultado(r) for r in resultados)
    resumen = _texto_resumen(resultados, **datos_ejecucion)
    ruta.write_text(
        encabezado + bloques + "\n\n" + resumen + "\n",
        encoding="utf-8",
    )
    return ruta
