import streamlit as st
import yt_dlp
import os

# Simulación de banners publicitarios
def mostrar_banner(posicion):
    st.image("https://via.placeholder.com/728x90?text=Banner+Publicidad+"+posicion, use_column_width=True)

# Inicializar historial en la sesión
if 'historial' not in st.session_state:
    st.session_state['historial'] = []

# Tabs para navegación
tab1, tab2 = st.tabs(["Descargar Video", "Biblioteca"])

with tab1:
    mostrar_banner("Superior")

    st.title("Descargador de videos de X (Twitter)")

    url = st.text_input("Pega aquí la URL del video de X (Twitter)")

    # Vista previa del video (si ya fue descargado antes)
    video_en_historial = next((item for item in st.session_state['historial'] if item['url'] == url), None)
    if url and video_en_historial:
        st.info("¡Este video ya está en tu biblioteca!")
        st.video(video_en_historial['preview_url'])
    elif url:
        # Intentar obtener la vista previa del video
        try:
            with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
                info = ydl.extract_info(url, download=False)
                preview_url = info.get('url', None)
                if preview_url:
                    st.video(preview_url)
        except Exception as e:
            st.warning("No se pudo cargar la vista previa.")

    # Simulación de anuncio antes de descargar
    if url:
        if st.button("Descargar video"):
            if video_en_historial:
                st.warning("Ya descargaste este video. Revisa tu biblioteca.")
            else:
                st.markdown("### [Aquí iría tu anuncio real de monetización]")
                st.image("https://via.placeholder.com/468x60?text=Anuncio+de+descarga", use_column_width=True)
                st.info("¡Espera unos segundos o haz clic en el anuncio para continuar!")
                if st.button("Continuar con la descarga"):
                    with st.spinner("Descargando video..."):
                        try:
                            output_dir = "downloads"
                            os.makedirs(output_dir, exist_ok=True)
                            ydl_opts = {
                                'outtmpl': os.path.join(output_dir, '%(title)s.%(ext)s'),
                                'format': 'mp4/best',
                                'quiet': True,
                            }
                            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                                info = ydl.extract_info(url, download=True)
                                filename = ydl.prepare_filename(info)
                                preview_url = info.get('url', None)
                            st.success("¡Descarga completada!")
                            with open(filename, "rb") as f:
                                st.download_button(
                                    label="Descargar archivo de video",
                                    data=f,
                                    file_name=os.path.basename(filename),
                                    mime="video/mp4"
                                )
                            # Guardar en historial
                            st.session_state['historial'].append({
                                'url': url,
                                'filename': os.path.basename(filename),
                                'preview_url': preview_url
                            })
                            os.remove(filename)
                        except Exception as e:
                            st.error(f"Ocurrió un error: {e}")

    mostrar_banner("Inferior")

with tab2:
    mostrar_banner("Superior")
    st.title("Biblioteca de videos descargados")
    if st.session_state['historial']:
        for item in st.session_state['historial']:
            st.write(f"**Archivo:** {item['filename']}")
            st.video(item['preview_url'])
            st.markdown("---")
    else:
        st.info("Aún no has descargado ningún video.")

    if st.button("Regresar a la página principal"):
        st.experimental_set_query_params(tab="Descargar Video")

    mostrar_banner("Inferior")
