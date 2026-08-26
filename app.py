import os
import sqlite3
from pathlib import Path
from datetime import datetime

import streamlit as st
import yt_dlp

APP_DIR = Path(__file__).resolve().parent
DOWNLOAD_DIR = APP_DIR / "downloads"
DB_PATH = APP_DIR / "library.db"
DOWNLOAD_DIR.mkdir(exist_ok=True)

st.set_page_config(page_title="Video Downloader", page_icon="▶️", layout="centered")


def db_connect():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            filename TEXT NOT NULL,
            filepath TEXT NOT NULL,
            duration INTEGER,
            thumbnail TEXT,
            created_at TEXT NOT NULL
        )"""
    )
    conn.commit()
    return conn


def get_video(url):
    with yt_dlp.YoutubeDL({"quiet": True, "noplaylist": True}) as ydl:
        return ydl.extract_info(url, download=False)


def save_video(url, info, filepath):
    conn = db_connect()
    conn.execute(
        """INSERT OR REPLACE INTO videos
        (url,title,filename,filepath,duration,thumbnail,created_at)
        VALUES (?,?,?,?,?,?,?)""",
        (
            url,
            info.get("title") or "Video",
            os.path.basename(filepath),
            str(filepath),
            info.get("duration"),
            info.get("thumbnail"),
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    conn.commit()
    conn.close()


def find_saved(url):
    conn = db_connect()
    row = conn.execute(
        "SELECT id,title,filename,filepath,duration,thumbnail,created_at FROM videos WHERE url=?",
        (url,),
    ).fetchone()
    conn.close()
    return row


def get_library():
    conn = db_connect()
    rows = conn.execute(
        "SELECT id,title,filename,filepath,duration,thumbnail,created_at FROM videos ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return rows


def delete_saved(video_id, filepath):
    try:
        Path(filepath).unlink(missing_ok=True)
    except OSError:
        pass
    conn = db_connect()
    conn.execute("DELETE FROM videos WHERE id=?", (video_id,))
    conn.commit()
    conn.close()


def clear_url():
    st.session_state["url_input"] = ""
    st.session_state["video_info"] = None
    st.session_state["selected_format"] = None


def format_options(info):
    options = []
    seen = set()
    for f in info.get("formats", []):
        fmt_id = f.get("format_id")
        ext = f.get("ext")
        height = f.get("height")
        vcodec = f.get("vcodec")
        acodec = f.get("acodec")
        if not fmt_id or fmt_id in seen or vcodec in (None, "none") or acodec in (None, "none"):
            continue
        if ext not in {"mp4", "webm", "mkv"}:
            continue
        label = f"{height or '?'}p • {ext} • {f.get('format_note') or 'video + audio'}"
        options.append((label, fmt_id))
        seen.add(fmt_id)
    options.sort(key=lambda x: int(x[0].split("p")[0]) if x[0].split("p")[0].isdigit() else 0, reverse=True)
    return options


if "video_info" not in st.session_state:
    st.session_state["video_info"] = None
if "url_input" not in st.session_state:
    st.session_state["url_input"] = ""
if "selected_format" not in st.session_state:
    st.session_state["selected_format"] = None

st.title("▶️ Video Downloader")
st.caption("Prototipo v2 basado en tu proyecto original")

# Navigation
page = st.radio("Sección", ["Descargar video", "Biblioteca"], horizontal=True, label_visibility="collapsed")

if page == "Descargar video":
    st.subheader("Descargar video")

    url = st.text_input(
        "Pega aquí la URL",
        key="url_input",
        placeholder="https://...",
        label_visibility="collapsed",
    )
    st.button("✕ Borrar enlace", on_click=clear_url, disabled=not bool(url), use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        analyze = st.button("🔎 Analizar", type="primary", use_container_width=True)
    with col2:
        if st.button("🔄 Descargar otro video", use_container_width=True):
            clear_url()
            st.rerun()

    if analyze:
        if not url.strip():
            st.warning("Pega primero un enlace.")
        else:
            try:
                with st.spinner("Analizando el enlace..."):
                    info = get_video(url.strip())
                st.session_state["video_info"] = info
                st.session_state["selected_format"] = None
            except Exception as exc:
                st.session_state["video_info"] = None
                st.error(f"No se pudo analizar el enlace: {exc}")

    info = st.session_state.get("video_info")
    if info:
        st.success("Información del video obtenida.")
        if info.get("thumbnail"):
            st.image(info["thumbnail"], use_container_width=True)
        st.markdown(f"### {info.get('title') or 'Video sin título'}")

        duration = info.get("duration")
        if duration:
            minutes, seconds = divmod(int(duration), 60)
            st.write(f"**Duración:** {minutes}:{seconds:02d}")

        saved = find_saved(url.strip())
        if saved and Path(saved[3]).exists():
            st.info("Este video ya está en tu biblioteca.")

        options = format_options(info)
        if options:
            labels = [x[0] for x in options]
            chosen = st.selectbox("Calidad / formato", labels)
            format_id = dict(options)[chosen]
        else:
            st.info("No se encontró un formato progresivo compatible. Se intentará el mejor formato disponible.")
            format_id = None

        if st.button("⬇️ Descargar video", type="primary", use_container_width=True):
            if saved and Path(saved[3]).exists():
                st.warning("Este video ya está descargado. Puedes abrirlo desde la Biblioteca.")
            else:
                try:
                    with st.spinner("Descargando video..."):
                        outtmpl = str(DOWNLOAD_DIR / "%(title).120s [%(id)s].%(ext)s")
                        opts = {
                            "outtmpl": outtmpl,
                            "noplaylist": True,
                            "quiet": True,
                            "format": format_id or "best[ext=mp4]/best",
                        }
                        with yt_dlp.YoutubeDL(opts) as ydl:
                            downloaded_info = ydl.extract_info(url.strip(), download=True)
                            filename = Path(ydl.prepare_filename(downloaded_info))

                        if not filename.exists():
                            candidates = sorted(DOWNLOAD_DIR.glob(f"*[{downloaded_info.get('id','')}].*"), key=lambda p: p.stat().st_mtime, reverse=True)
                            if not candidates:
                                raise FileNotFoundError("No se encontró el archivo descargado.")
                            filename = candidates[0]

                        save_video(url.strip(), downloaded_info, filename)

                    st.success("¡Descarga completada!")
                    with open(filename, "rb") as video_file:
                        st.download_button(
                            "💾 Guardar archivo en el dispositivo",
                            data=video_file,
                            file_name=filename.name,
                            mime="video/mp4",
                            use_container_width=True,
                        )
                    st.info("El archivo también quedó registrado en tu Biblioteca.")
                except Exception as exc:
                    st.error(f"Ocurrió un error durante la descarga: {exc}")

    st.divider()
    st.caption("Nota: esta aplicación no intenta saltar DRM, autenticación ni restricciones de acceso. La descarga depende de que el contenido y el proveedor permitan obtenerlo mediante los mecanismos disponibles.")

else:
    st.subheader("📚 Biblioteca")
    rows = get_library()
    if not rows:
        st.info("Aún no hay videos descargados.")
    else:
        for video_id, title, filename, filepath, duration, thumbnail, created_at in rows:
            with st.container(border=True):
                cols = st.columns([1, 2])
                with cols[0]:
                    if thumbnail:
                        st.image(thumbnail, use_container_width=True)
                with cols[1]:
                    st.markdown(f"**{title}**")
                    st.caption(f"{filename} • {created_at}")
                    path = Path(filepath)
                    if path.exists():
                        with open(path, "rb") as f:
                            st.download_button(
                                "💾 Descargar",
                                data=f,
                                file_name=filename,
                                mime="video/mp4",
                                key=f"download_{video_id}",
                            )
                        if st.button("🗑️ Eliminar de biblioteca", key=f"delete_{video_id}"):
                            delete_saved(video_id, filepath)
                            st.rerun()
                    else:
                        st.warning("El archivo ya no existe en el servidor.")
                        if st.button("🗑️ Quitar registro", key=f"delete_missing_{video_id}"):
                            delete_saved(video_id, filepath)
                            st.rerun()
