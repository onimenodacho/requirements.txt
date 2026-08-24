import streamlit as st
import yt_dlp
import os

st.title("Descargador de videos de X (Twitter)")

url = st.text_input("Pega aquí la URL del video de X (Twitter)")

if st.button("Descargar video"):
    if url.strip() == "":
        st.warning("Por favor, ingresa una URL válida.")
    else:
        with st.spinner("Descargando video..."):
            try:
                # Carpeta temporal para guardar el video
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
                st.success("¡Descarga completada!")
                with open(filename, "rb") as f:
                    st.download_button(
                        label="Descargar archivo de video",
                        data=f,
                        file_name=os.path.basename(filename),
                        mime="video/mp4"
                    )
                # Limpieza opcional
                os.remove(filename)
            except Exception as e:
                st.error(f"Ocurrió un error: {e}")
