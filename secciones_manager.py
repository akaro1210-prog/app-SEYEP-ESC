import os
import re
import streamlit as st
from project_manager import obtener_val, obtener_ver


def _limpiar_label(texto: str) -> str:
    """Convierte un identificador en una etiqueta ASCII segura para \\label y nombres de archivo."""
    limpio = re.sub(r"[^a-zA-Z0-9_]+", "_", str(texto or "")).strip("_")
    return limpio or "custom"


def _guardar_imagen_png(uploaded_file, nombre_destino: str) -> bool:
    """Guarda cualquier imagen subida convirtiéndola de forma segura a PNG para pdfLaTeX."""
    if uploaded_file is None:
        return False
    try:
        from PIL import Image
        img = Image.open(uploaded_file)
        img = img.convert("RGBA") if img.mode in ("RGBA", "P") else img.convert("RGB")
        img.save(nombre_destino, "PNG")
    except Exception:
        with open(nombre_destino, "wb") as f_img:
            f_img.write(uploaded_file.getbuffer())
    return True

# Diccionario maestro de las 10 secciones estándar del informe ESC
SECCIONES_ESTANDAR = {
    "sec_1": {
        "numero": "1",
        "nombre": "Resumen Ejecutivo y Supuestos",
        "latex_sec": "RESUMEN EJECUTIVO",
        "descripcion": "Objetivo, marco CREG 174, supuestos de crecimiento UPME/OR y resumen ejecutivo.",
    },
    "sec_2": {
        "numero": "2",
        "nombre": "Descripción General del Proyecto",
        "latex_sec": "DESCRIPCIÓN GENERAL DEL PROYECTO",
        "descripcion": "Coordenadas geográficas, especificaciones generales, módulos solares e inversores.",
    },
    "sec_3": {
        "numero": "3",
        "nombre": "Parámetros Eléctricos de los Equipos y Operación Declarada",
        "latex_sec": "PARÁMETROS ELÉCTRICOS DE LOS EQUIPOS Y OPERACIÓN DECLARADA",
        "descripcion": "Modelado de red, conductores, transformador elevador y diagrama unifilar del parque.",
    },
    "sec_4": {
        "numero": "4",
        "nombre": "Información de Entrada y Supuestos de Salida",
        "latex_sec": "INFORMACIÓN DE ENTRADA Y SUPUESTOS DE SALIDA",
        "descripcion": "Zona de influencia del circuito, horizonte de análisis, curvas de demanda y producción.",
    },
    "sec_5": {
        "numero": "5",
        "nombre": "Metodología de Análisis",
        "latex_sec": "METODOLOGÍA",
        "descripcion": "Criterios normativos CREG 021 de 2022 y metodología para flujo de carga y cortocircuito.",
    },
    "sec_6": {
        "numero": "6",
        "nombre": "Descripción de los Escenarios de Análisis",
        "latex_sec": "DESCRIPCIÓN DE LOS ESCENARIOS DE ANÁLISIS",
        "descripcion": "Escenarios analizados: demanda mínima/máxima con y sin proyecto solar fotovoltaico.",
    },
    "sec_7": {
        "numero": "7",
        "nombre": "Resultados de los Análisis Eléctricos",
        "latex_sec": "RESULTADOS DE LOS ANÁLISIS ELÉCTRICOS.",
        "descripcion": "Flujo de carga AC, perfiles de tensión, contingencias N-1, pérdidas y cortocircuito.",
    },
    "sec_8": {
        "numero": "8",
        "nombre": "Verificación de Protecciones",
        "latex_sec": "VERIFICACIÓN DE PROTECCIONES",
        "descripcion": "Sistema AC, coordinación de protecciones 50/51, sobretensiones 59/27, anti-isla y tabla sistemática.",
    },
    "sec_9": {
        "numero": "9",
        "nombre": "Conclusiones",
        "latex_sec": "CONCLUSIONES",
        "descripcion": "Concepto técnico final de viabilidad de conexión del proyecto a la red del OR.",
    },
    "sec_10": {
        "numero": "10",
        "nombre": "Anexos",
        "latex_sec": "ANEXOS",
        "descripcion": "Gráficas de flujo de carga de PowerFactory, perfiles de tensión y curvas de protecciones.",
    },
}

# Subsecciones individuales que pueden marcarse como opcionales
SUBSECCIONES_ESTANDAR = {
    # Sección 1
    "subsec_1_1": {"sec_padre": "sec_1", "numero": "1.1", "nombre": "Objetivo y alcance"},
    "subsec_1_2": {"sec_padre": "sec_1", "numero": "1.2", "nombre": "Supuestos y herramienta de modelación"},
    "subsec_1_3": {"sec_padre": "sec_1", "numero": "1.3", "nombre": "Resumen de los principales resultados"},
    # Sección 2
    "subsec_2_1": {"sec_padre": "sec_2", "numero": "2.1", "nombre": "Información del proyecto y coordenadas"},
    # Sección 3
    "subsec_3_1": {"sec_padre": "sec_3", "numero": "3.1", "nombre": "Equipos (Paneles e Inversores)"},
    "subsec_3_2": {"sec_padre": "sec_3", "numero": "3.2", "nombre": "Información del Operador de Red (OR)"},
    # Sección 4
    "subsec_4_1": {"sec_padre": "sec_4", "numero": "4.1", "nombre": "Modelo de la zona de influencia (Unifilar)"},
    "subsec_4_2": {"sec_padre": "sec_4", "numero": "4.2", "nombre": "Horizonte de análisis"},
    "subsec_4_3": {"sec_padre": "sec_4", "numero": "4.3", "nombre": "Demanda de potencia del circuito"},
    "subsec_4_4": {"sec_padre": "sec_4", "numero": "4.4", "nombre": "Energía producida vs. Energía demandada"},
    # Sección 5
    "subsec_5_1": {"sec_padre": "sec_5", "numero": "5.1", "nombre": "Criterios técnicos normativos"},
    "subsec_5_2": {"sec_padre": "sec_5", "numero": "5.2", "nombre": "Descripción de los análisis a realizar"},
    # Sección 6
    "subsec_6_1": {"sec_padre": "sec_6", "numero": "6.1", "nombre": "Variables y escenarios de demanda/generación"},
    # Sección 7
    "subsec_7_1": {"sec_padre": "sec_7", "numero": "7.1", "nombre": "Flujo de carga AC en estado estable"},
    "subsec_7_2": {"sec_padre": "sec_7", "numero": "7.2", "nombre": "Análisis de contingencia (N-1)"},
    "subsec_7_3": {"sec_padre": "sec_7", "numero": "7.3", "nombre": "Cálculo de pérdidas en el SDL"},
    "subsec_7_4": {"sec_padre": "sec_7", "numero": "7.4", "nombre": "Verificación de cortocircuito (IEC 60909)"},
    "subsec_7_5": {"sec_padre": "sec_7", "numero": "7.5", "nombre": "Calidad de potencia (IEEE 1547)"},
    "subsec_7_6": {"sec_padre": "sec_7", "numero": "7.6", "nombre": "Análisis para evitar funcionamiento en isla"},
    # Sección 8
    "subsec_8_1": {"sec_padre": "sec_8", "numero": "8.1", "nombre": "Parámetros del Sistema AC"},
    "subsec_8_2": {"sec_padre": "sec_8", "numero": "8.2", "nombre": "Equipos y filosofía de protección"},
    "subsec_8_3": {"sec_padre": "sec_8", "numero": "8.3", "nombre": "Ajustes de protección del Reconectador"},
    "subsec_8_4": {"sec_padre": "sec_8", "numero": "8.4", "nombre": "Resumen de protecciones sistemáticas (CNO)"},
    # Sección 9 y 10
    "subsec_9_1": {"sec_padre": "sec_9", "numero": "9.1", "nombre": "Concepto técnico y conclusiones"},
    "subsec_10_1": {"sec_padre": "sec_10", "numero": "10.1", "nombre": "Gráficas de flujos de carga y perfiles"},
}


def inicializar_estado_secciones():
    """Garantiza que las estructuras de datos de secciones y subsecciones existan en st.session_state."""
    if "secciones_activas" not in st.session_state:
        st.session_state["secciones_activas"] = {
            sec_id: True for sec_id in SECCIONES_ESTANDAR
        }
    else:
        # Asegurar que todas las llaves existan
        for sec_id in SECCIONES_ESTANDAR:
            if sec_id not in st.session_state["secciones_activas"]:
                st.session_state["secciones_activas"][sec_id] = True

    if "subsecciones_activas" not in st.session_state:
        st.session_state["subsecciones_activas"] = {
            sub_id: True for sub_id in SUBSECCIONES_ESTANDAR
        }
    else:
        # Asegurar que todas las llaves existan
        for sub_id in SUBSECCIONES_ESTANDAR:
            if sub_id not in st.session_state["subsecciones_activas"]:
                st.session_state["subsecciones_activas"][sub_id] = True

    if "secciones_personalizadas" not in st.session_state:
        st.session_state["secciones_personalizadas"] = []


def esta_seccion_activa(sec_id: str) -> bool:
    """Verifica si una sección principal está activa."""
    inicializar_estado_secciones()
    cargadas = st.session_state.get("esc_params_cargados", {})
    if isinstance(cargadas, dict) and f"incluir_{sec_id}" in cargadas:
        return bool(cargadas[f"incluir_{sec_id}"])
    return bool(st.session_state["secciones_activas"].get(sec_id, True))


def esta_subseccion_activa(subsec_id: str) -> bool:
    """Verifica si una subsección específica está activa."""
    inicializar_estado_secciones()
    info_sub = SUBSECCIONES_ESTANDAR.get(subsec_id)
    if info_sub:
        sec_padre = info_sub.get("sec_padre")
        if sec_padre and not esta_seccion_activa(sec_padre):
            return False
    cargadas = st.session_state.get("esc_params_cargados", {})
    if isinstance(cargadas, dict) and f"incluir_{subsec_id}" in cargadas:
        return bool(cargadas[f"incluir_{subsec_id}"])
    return bool(st.session_state["subsecciones_activas"].get(subsec_id, True))


def render_control_seccion(sec_id: str, titulo: str) -> bool:
    """
    Control principal de sección: permite activarla o quitarla (marcarla como opcional).
    """
    inicializar_estado_secciones()
    ver = obtener_ver()
    val_default = esta_seccion_activa(sec_id)
    key_widget = f"chk_opcional_{sec_id}_{ver}"
    
    with st.container(border=True):
        col_chk, col_status = st.columns([3.5, 1.2])
        with col_chk:
            activa = st.checkbox(
                f"📑 **Sección Completa:** {titulo}",
                value=val_default,
                key=key_widget,
                help=f"Desmarca esta casilla si {titulo} es opcional y deseas retirarla del documento LaTeX/PDF."
            )
        with col_status:
            if activa:
                st.markdown(
                    "<span style='color: #10b981; font-weight: bold;'>✅ Sección Activa</span>",
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    "<span style='color: #f59e0b; font-weight: bold;'>⏸️ Omitida (Opcional)</span>",
                    unsafe_allow_html=True
                )
        
        st.session_state["secciones_activas"][sec_id] = activa
        
        if not activa:
            st.info(
                f"ℹ️ **Sección opcional omitida:** {titulo} no se generará en el archivo `.tex` ni en el `.pdf` final. "
                "Los números del resto de secciones se reajustarán automáticamente."
            )
        return activa


def render_control_subseccion(subsec_id: str, titulo: str) -> bool:
    """
    Control específico de subsección: permite incluir u omitir una subsección individual.
    """
    inicializar_estado_secciones()
    ver = obtener_ver()
    info_sub = SUBSECCIONES_ESTANDAR.get(subsec_id, {})
    sec_padre = info_sub.get("sec_padre")
    padre_activo = esta_seccion_activa(sec_padre) if sec_padre else True
    
    val_default = esta_subseccion_activa(subsec_id) and padre_activo
    key_widget = f"chk_subsec_{subsec_id}_{ver}"
    
    with st.container(border=True):
        c_s1, c_s2 = st.columns([3.6, 1.4])
        with c_s1:
            activa = st.checkbox(
                f"📌 **Subsección {info_sub.get('numero', '')}:** {titulo}",
                value=val_default,
                disabled=not padre_activo,
                key=key_widget,
                help=f"Desmarca para marcar esta subsección como opcional y excluirla del informe compilado."
            )
        with c_s2:
            if not padre_activo:
                st.markdown("<span style='color: #94a3b8; font-size: 0.85rem;'>⏸️ Sección Padre Omitida</span>", unsafe_allow_html=True)
            elif activa:
                st.markdown("<span style='color: #10b981; font-weight: bold; font-size: 0.85rem;'>✅ Subsección Activa</span>", unsafe_allow_html=True)
            else:
                st.markdown("<span style='color: #f59e0b; font-weight: bold; font-size: 0.85rem;'>⏸️ Opcional (Omitida)</span>", unsafe_allow_html=True)
        
        if not activa and padre_activo:
            st.warning(f"⚠️ *Subsección opcional omitida:* '{titulo}' NO se incluirá en el PDF ni en el código LaTeX final.")
    
    st.session_state["subsecciones_activas"][subsec_id] = activa and padre_activo
    return activa and padre_activo


def render_boton_agregar_seccion(sec_padre: str, titulo_padre: str):
    """
    Renderiza el botón para agregar nuevas secciones o subsecciones asociadas a una sección del documento,
    así como el editor para todas las secciones adicionales agregadas a este punto.
    """
    inicializar_estado_secciones()
    ver = obtener_ver()
    
    st.markdown("---")
    col_btn, col_info = st.columns([1.5, 2])
    with col_btn:
        if st.button(
            f"➕ Agregar Nueva Sección / Subsección en {titulo_padre}",
            key=f"btn_add_sec_{sec_padre}_{ver}",
            use_container_width=True
        ):
            ids_existentes = {s.get("id") for s in st.session_state["secciones_personalizadas"]}
            num_sig = 1
            while f"custom_{sec_padre}_{num_sig}" in ids_existentes:
                num_sig += 1
            nuevo_id = f"custom_{sec_padre}_{num_sig}"
            st.session_state["secciones_personalizadas"].append({
                "id": nuevo_id,
                "padre": sec_padre,
                "titulo": f"Nueva Subsección de {titulo_padre}",
                "nivel": "Subsección (\\subsection)",
                "contenido": "Redacta aquí el contenido técnico o explicativo de esta sección adicional...",
                "incluir_tabla": False,
                "tabla_caption": "Tabla adicional de parámetros",
                "tabla_texto": "",
                "incluir_figura": False,
                "figura_nombre": "",
                "figura_caption": "",
                "imagenes": []
            })
            st.rerun()
    with col_info:
        st.caption("Permite expandir el documento con secciones personalizadas (subsecciones, tablas o múltiples imágenes como Figuras o Tablas).")

    # Renderizar las secciones personalizadas existentes para este padre
    personalizadas = [
        s for s in st.session_state["secciones_personalizadas"]
        if s.get("padre") == sec_padre
    ]
    
    if personalizadas:
        st.markdown(f"#### 📑 Secciones adicionales agregadas a {titulo_padre} ({len(personalizadas)})")
        indices_a_eliminar = []
        
        for idx_local, sec_cust in enumerate(personalizadas):
            id_cust = sec_cust.get("id", f"{sec_padre}_{idx_local}")
            id_cust_limpio = _limpiar_label(id_cust)

            # Migración automática desde formato anterior de una sola imagen
            if "imagenes" not in sec_cust or not isinstance(sec_cust.get("imagenes"), list):
                lista_migrada = []
                if sec_cust.get("incluir_figura") and sec_cust.get("figura_nombre"):
                    lista_migrada.append({
                        "id": "img_1",
                        "tipo": "Figura",
                        "titulo": sec_cust.get("figura_caption", "Gráfica complementaria") or "Gráfica complementaria",
                        "archivo": sec_cust.get("figura_nombre", ""),
                        "label": f"fig:{id_cust_limpio}_img_1",
                    })
                sec_cust["imagenes"] = lista_migrada

            with st.container(border=True):
                c_top1, c_top2 = st.columns([3, 1])
                with c_top1:
                    st.markdown(f"**Sección Adicional #{idx_local + 1}**")
                with c_top2:
                    if st.button("🗑️ Quitar Sección", key=f"del_sec_{id_cust}_{ver}", type="secondary"):
                        indices_a_eliminar.append(sec_cust)
                
                col_t, col_n = st.columns([2.5, 1.5])
                with col_t:
                    nuevo_titulo = st.text_input(
                        "Título de la nueva sección/subsección:",
                        value=sec_cust.get("titulo", ""),
                        key=f"cust_tit_{id_cust}_{ver}"
                    )
                    sec_cust["titulo"] = nuevo_titulo
                with col_n:
                    niveles = [
                        "Subsección (\\subsection)",
                        "Sub-subsección (\\subsubsection)",
                        "Sección Principal (\\section)",
                    ]
                    idx_nivel = 0
                    if sec_cust.get("nivel") in niveles:
                        idx_nivel = niveles.index(sec_cust.get("nivel"))
                    nuevo_nivel = st.selectbox(
                        "Nivel jerárquico LaTeX:",
                        options=niveles,
                        index=idx_nivel,
                        key=f"cust_niv_{id_cust}_{ver}"
                    )
                    sec_cust["nivel"] = nuevo_nivel
                
                nuevo_contenido = st.text_area(
                    "Contenido / Párrafos de la sección (soporta comandos LaTeX como \\cref{fig:...} o \\cref{tab:...}):",
                    value=sec_cust.get("contenido", ""),
                    height=100,
                    key=f"cust_cnt_{id_cust}_{ver}"
                )
                sec_cust["contenido"] = nuevo_contenido

                with st.expander(
                    f"🖼️ Imágenes (Figuras / Tablas) y Tabla de Datos ({len(sec_cust['imagenes'])} imagen(es))",
                    expanded=True
                ):
                    # --- BLOQUE DE IMÁGENES MÚLTIPLES (FIGURA O TABLA) ---
                    st.markdown("##### 🖼️ Imágenes de la sección (autoajustables y registradas en el índice)")
                    st.caption(
                        "Sube una o varias imágenes. Cada una se autoajusta al tamaño de la página sin distorsionarse, "
                        "usa el mismo formato de título del documento (**FIGURA X.** o **TABLA X.**) y se registra "
                        "automáticamente en el **Índice de Figuras** o en el **Índice de Tablas**, según elijas."
                    )

                    up_ver = int(sec_cust.get("up_ver", 0))
                    up_multi = st.file_uploader(
                        "📤 Subir una o varias imágenes (PNG, JPG, JPEG):",
                        type=["png", "jpg", "jpeg"],
                        accept_multiple_files=True,
                        key=f"cust_multi_up_{id_cust}_{up_ver}_{ver}"
                    )
                    if up_multi:
                        ids_img = {im.get("id") for im in sec_cust["imagenes"]}
                        n_img = 1
                        agregadas = 0
                        for arch_up in up_multi:
                            while f"img_{n_img}" in ids_img:
                                n_img += 1
                            img_id_new = f"img_{n_img}"
                            ids_img.add(img_id_new)
                            nom_img = f"custom_img_{id_cust_limpio}_{img_id_new}.png"
                            if _guardar_imagen_png(arch_up, nom_img):
                                tit_base = os.path.splitext(getattr(arch_up, "name", f"Imagen {n_img}"))[0].replace("_", " ").strip()
                                sec_cust["imagenes"].append({
                                    "id": img_id_new,
                                    "tipo": "Figura",
                                    "titulo": tit_base or f"Imagen {n_img} - {nuevo_titulo}",
                                    "archivo": nom_img,
                                    "label": f"fig:{id_cust_limpio}_{img_id_new}",
                                })
                                agregadas += 1
                        if agregadas > 0:
                            sec_cust["up_ver"] = up_ver + 1
                            st.rerun()

                    imgs_a_eliminar = []
                    for idx_img, img_item in enumerate(sec_cust["imagenes"]):
                        img_id = img_item.get("id", f"img_{idx_img + 1}")
                        img_id_limpio = _limpiar_label(img_id)
                        arch_actual = str(img_item.get("archivo", "")).strip()
                        estado_img = "✅ En carpeta" if (arch_actual and os.path.exists(arch_actual)) else "⚠️ Pendiente"

                        with st.container(border=True):
                            ci_h1, ci_h2 = st.columns([3.5, 1])
                            with ci_h1:
                                st.markdown(f"**Imagen #{idx_img + 1}** (`{arch_actual or 'sin archivo'}` — {estado_img})")
                            with ci_h2:
                                if st.button("🗑️ Quitar", key=f"del_img_{id_cust}_{img_id}_{ver}", type="secondary"):
                                    imgs_a_eliminar.append(img_item)

                            opciones_tipo = [
                                "Figura (Índice de Figuras)",
                                "Tabla (Índice de Tablas)",
                            ]
                            tipo_guardado = str(img_item.get("tipo", "Figura"))
                            idx_tipo = 1 if "tabla" in tipo_guardado.lower() else 0
                            tipo_sel = st.radio(
                                "Registrar en el informe como:",
                                options=opciones_tipo,
                                index=idx_tipo,
                                horizontal=True,
                                key=f"cust_img_tipo_{id_cust}_{img_id}_{ver}",
                                help="Elige 'Figura' para registrarla en el Índice de Figuras (título FIGURA X. abajo) o 'Tabla' para el Índice de Tablas (título TABLA X. arriba)."
                            )
                            es_tabla_img = tipo_sel.startswith("Tabla")
                            img_item["tipo"] = "Tabla" if es_tabla_img else "Figura"
                            pref_lbl = "tab" if es_tabla_img else "fig"
                            lbl_img = f"{pref_lbl}:{id_cust_limpio}_{img_id_limpio}"
                            img_item["label"] = lbl_img

                            etiqueta_cap = "Título de la Tabla (TABLA X.):" if es_tabla_img else "Título de la Figura (FIGURA X.):"
                            tit_img = st.text_input(
                                etiqueta_cap,
                                value=img_item.get("titulo", "Tabla complementaria" if es_tabla_img else "Figura complementaria"),
                                key=f"cust_img_tit_{id_cust}_{img_id}_{ver}"
                            )
                            img_item["titulo"] = tit_img
                            st.caption(
                                f"🔗 Se registrará en el **{'Índice de Tablas' if es_tabla_img else 'Índice de Figuras'}** "
                                f"con el formato del documento. Referencia cruzada para tu texto: `\\cref{{{lbl_img}}}`"
                            )

                            if img_item.get("archivo") and os.path.exists(img_item["archivo"]):
                                st.image(img_item["archivo"], caption=img_item.get("titulo", ""), width=340)
                            else:
                                up_reemp = st.file_uploader(
                                    f"Cargar/Reemplazar imagen #{idx_img + 1}:",
                                    type=["png", "jpg", "jpeg"],
                                    key=f"cust_img_file_{id_cust}_{img_id}_{ver}"
                                )
                                if up_reemp is not None:
                                    nom_img = f"custom_img_{id_cust_limpio}_{img_id_limpio}.png"
                                    if _guardar_imagen_png(up_reemp, nom_img):
                                        img_item["archivo"] = nom_img
                                        st.rerun()

                    if imgs_a_eliminar:
                        for im_del in imgs_a_eliminar:
                            if im_del in sec_cust["imagenes"]:
                                sec_cust["imagenes"].remove(im_del)
                        st.rerun()

                    # Sincronizar campos legacy para compatibilidad
                    if sec_cust["imagenes"]:
                        sec_cust["incluir_figura"] = True
                        sec_cust["figura_nombre"] = sec_cust["imagenes"][0].get("archivo", "")
                        sec_cust["figura_caption"] = sec_cust["imagenes"][0].get("titulo", "")
                    else:
                        sec_cust["incluir_figura"] = False
                        sec_cust["figura_nombre"] = ""
                        sec_cust["figura_caption"] = ""

                    st.markdown("---")
                    # --- BLOQUE DE TABLA DE DATOS (CSV / LATEX) ---
                    st.markdown("##### 📊 Tabla de Datos Editable (opcional — texto CSV o filas LaTeX)")
                    inc_tab = st.checkbox(
                        "Incluir Tabla de Datos (se registra en el Índice de Tablas)",
                        value=sec_cust.get("incluir_tabla", False),
                        key=f"cust_inctab_{id_cust}_{ver}"
                    )
                    sec_cust["incluir_tabla"] = inc_tab
                    if inc_tab:
                        lbl_tab_datos = f"tab:{id_cust_limpio}_datos"
                        sec_cust["tabla_label"] = lbl_tab_datos
                        sec_cust["tabla_caption"] = st.text_input(
                            "Título de la tabla (TABLA X.):",
                            value=sec_cust.get("tabla_caption", "Tabla adicional de parámetros"),
                            key=f"cust_tabcap_{id_cust}_{ver}"
                        )
                        st.caption(f"🔗 Referencia cruzada para tu texto: `\\cref{{{lbl_tab_datos}}}`")
                        sec_cust["tabla_texto"] = st.text_area(
                            "Filas LaTeX o valores separados por comas (CSV; la primera fila será el encabezado azul):",
                            value=sec_cust.get("tabla_texto", "Parámetro, Valor\nEjemplo 1, 100"),
                            key=f"cust_tabtxt_{id_cust}_{ver}"
                        )
                
        if indices_a_eliminar:
            for item in indices_a_eliminar:
                if item in st.session_state["secciones_personalizadas"]:
                    st.session_state["secciones_personalizadas"].remove(item)
            st.rerun()


def obtener_diccionario_secciones():
    """Retorna el estado completo de secciones y subsecciones para exportar o compilar."""
    inicializar_estado_secciones()
    res = {}
    for sec_id, activa in st.session_state["secciones_activas"].items():
        res[f"incluir_{sec_id}"] = activa
    for sub_id, activa in st.session_state["subsecciones_activas"].items():
        res[f"incluir_{sub_id}"] = activa
    res["secciones_personalizadas"] = list(st.session_state["secciones_personalizadas"])
    return res


def render_resumen_estructura_documento():
    """Panel global para visualizar y configurar rápidamente toda la estructura de secciones y subsecciones."""
    inicializar_estado_secciones()
    ver = obtener_ver()
    
    total_sec = len(SECCIONES_ESTANDAR)
    activas_sec = sum(1 for sid in SECCIONES_ESTANDAR if st.session_state["secciones_activas"].get(sid, True))
    total_sub = len(SUBSECCIONES_ESTANDAR)
    activas_sub = sum(1 for subid in SUBSECCIONES_ESTANDAR if esta_subseccion_activa(subid))
    
    st.markdown("### 📚 Gestor Global de Secciones y Subsecciones Opcionales")
    st.info(
        f"📊 **Resumen del Documento:** {activas_sec}/{total_sec} Secciones activas | "
        f"{activas_sub}/{total_sub} Subsecciones activas. "
        "Puedes desmarcar cualquier sección completa o subsección individual para hacerla opcional y omitirla del PDF."
    )
    
    col_b_act, col_b_des = st.columns([1, 1])
    with col_b_act:
        if st.button("✅ Activar Todas las Secciones y Subsecciones", key=f"btn_act_all_{ver}", use_container_width=True):
            for sid in SECCIONES_ESTANDAR:
                st.session_state["secciones_activas"][sid] = True
            for subid in SUBSECCIONES_ESTANDAR:
                st.session_state["subsecciones_activas"][subid] = True
            st.rerun()
    with col_b_des:
        if st.button("🔄 Restaurar Estado por Defecto", key=f"btn_reset_all_{ver}", use_container_width=True):
            for sid in SECCIONES_ESTANDAR:
                st.session_state["secciones_activas"][sid] = True
            for subid in SUBSECCIONES_ESTANDAR:
                st.session_state["subsecciones_activas"][subid] = True
            st.rerun()

    with st.expander("🔍 Explorar Árbol Completo de Secciones y Subsecciones", expanded=True):
        for sec_id, info in SECCIONES_ESTANDAR.items():
            act_sec = st.session_state["secciones_activas"].get(sec_id, True)
            c1, c2 = st.columns([3.5, 1.2])
            with c1:
                nuevo_act_sec = st.checkbox(
                    f"**Sección {info['numero']}: {info['nombre']}**",
                    value=act_sec,
                    key=f"chk_m_sec_{sec_id}_{ver}"
                )
                st.session_state["secciones_activas"][sec_id] = nuevo_act_sec
            with c2:
                if nuevo_act_sec:
                    st.markdown("<span style='color: #10b981; font-weight: bold;'>✅ Sección Activa</span>", unsafe_allow_html=True)
                else:
                    st.markdown("<span style='color: #f59e0b; font-weight: bold;'>⏸️ Omitida</span>", unsafe_allow_html=True)
            
            # Mostrar las subsecciones de esta sección
            subs_de_sec = [
                (sid, sinfo) for sid, sinfo in SUBSECCIONES_ESTANDAR.items()
                if sinfo.get("sec_padre") == sec_id
            ]
            if subs_de_sec:
                with st.container():
                    st.markdown("<div style='margin-left: 28px; padding-left: 10px; border-left: 2px solid #3b82f6;'>", unsafe_allow_html=True)
                    for sub_id, sinfo in subs_de_sec:
                        act_sub = esta_subseccion_activa(sub_id) and nuevo_act_sec
                        c_s1, c_s2 = st.columns([3.5, 1.2])
                        with c_s1:
                            nuevo_act_sub = st.checkbox(
                                f"Subsección {sinfo['numero']}: {sinfo['nombre']}",
                                value=act_sub,
                                disabled=not nuevo_act_sec,
                                key=f"chk_m_sub_{sub_id}_{ver}"
                            )
                            st.session_state["subsecciones_activas"][sub_id] = nuevo_act_sub
                        with c_s2:
                            if not nuevo_act_sec:
                                st.caption("⏸️ Padre Omitido")
                            elif nuevo_act_sub:
                                st.caption("✅ Activa")
                            else:
                                st.caption("⏸️ Opcional Omitida")
                    st.markdown("</div>", unsafe_allow_html=True)
            st.markdown("<hr style='margin: 8px 0; border: none; border-top: 1px solid #334155;'>", unsafe_allow_html=True)
