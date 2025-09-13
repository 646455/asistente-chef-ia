import streamlit as st
from PIL import Image
import utils
from gtts import gTTS
import os
import tempfile
import time
import re

st.set_page_config(layout="centered")

# CSS personalizado para equilibrar las dimensiones de los componentes
st.markdown("""
<style>
/* Ajustar el tamaño del file uploader para que coincida con camera input */
[data-testid="stFileUploader"] {
    height: 200px !important;
    min-height: 200px !important;
}

/* Ajustar el área de drop del file uploader */
[data-testid="stFileUploader"] > div {
    height: 180px !important;
    min-height: 180px !important;
}

/* Ajustar el camera input para consistencia */
[data-testid="stCameraInput"] {
    height: 200px !important;
    min-height: 200px !important;
}

/* Centrar el contenido de los contenedores */
.css-1kyxreq {
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
}
</style>
""", unsafe_allow_html=True)

def extract_time_from_step(step_text):
    """Extrae el tiempo en minutos del texto de un paso de la receta"""
    # Buscar patrones más amplios y variados
    patterns = [
        # Minutos
        r'(\d+)\s*minutos?',
        r'(\d+)\s*min\.?',
        r'(\d+)\s*mins?\.?',
        r'(\d+)\s*minuto',
        # Horas
        r'(\d+)\s*horas?',
        r'(\d+)\s*h\.?',
        r'(\d+)\s*hrs?\.?',
        r'(\d+)\s*hora',
        # Segundos
        r'(\d+)\s*segundos?',
        r'(\d+)\s*seg\.?',
        r'(\d+)\s*secs?\.?',
        # Formatos con "por" o "durante"
        r'por\s+(\d+)\s*minutos?',
        r'por\s+(\d+)\s*horas?',
        r'durante\s+(\d+)\s*minutos?',
        r'durante\s+(\d+)\s*horas?',
        # Formatos con "a fuego" o similares
        r'(\d+)\s*minutos?\s+a\s+fuego',
        r'(\d+)\s*horas?\s+a\s+fuego',
    ]

    for pattern in patterns:
        match = re.search(pattern, step_text, re.IGNORECASE)
        if match:
            time_value = int(match.group(1))

            # Convertir horas a minutos
            if any(word in pattern.lower() for word in ['hora', 'h', 'hr']):
                time_value *= 60
            # Convertir segundos a minutos
            elif any(word in pattern.lower() for word in ['segundo', 'seg', 'sec']):
                time_value = max(1, time_value // 60)  # Mínimo 1 minuto

            return time_value

    return None

def countdown_timer(minutes, step_number):
    """Muestra un temporizador de cuenta regresiva"""
    placeholder = st.empty()

    total_seconds = minutes * 60

    for remaining_seconds in range(total_seconds, -1, -1):
        mins, secs = divmod(remaining_seconds, 60)
        time_str = f"⏱️ **Temporizador Paso {step_number}:** {mins:02d}:{secs:02d}"

        if remaining_seconds > 0:
            placeholder.markdown(f"### {time_str}")
            time.sleep(1)
        else:
            placeholder.markdown("### ⏰ **¡TIEMPO TERMINADO!** 🎉")
            st.success(f"¡El temporizador del Paso {step_number} ha terminado!")
            # Reproducir un sonido de notificación (simulado)
            st.balloons()
            break

def interactive_chef_mode(recipe_data):
    """Modo Chef Interactivo que guía paso a paso"""
    st.markdown("---")
    st.markdown("## 👨‍🍳 **MODO CHEF INTERACTIVO**")

    # Estado del modo chef
    if 'chef_mode' not in st.session_state:
        st.session_state.chef_mode = {
            'active': False,
            'current_step': 0,
            'total_steps': len(recipe_data['instructions'])
        }

    chef_state = st.session_state.chef_mode
    current_step = chef_state['current_step']
    total_steps = chef_state['total_steps']

    # Barra de progreso
    progress = (current_step) / total_steps if total_steps > 0 else 0
    st.progress(progress)
    st.markdown(f"**Paso {current_step + 1} de {total_steps}**")

    if current_step < total_steps:
        step = recipe_data['instructions'][current_step]

        # Mostrar el paso actual
        st.markdown(f"### 📝 **Paso Actual:**")
        st.info(step)

        # Auto-reproducción si está activada
        if st.session_state.get('chef_auto_play', True):
            step_text = f"Paso {current_step + 1}: {step}"
            with st.spinner("Generando audio del paso..."):
                # Crear audio solo para este paso
                if 'selected_voice' in st.session_state and st.session_state.voices:
                    selected_voice = st.session_state.voices[st.session_state.selected_voice]
                    tts = gTTS(text=step_text, lang=selected_voice['lang'], tld=selected_voice['tld'], slow=False)
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as temp_file:
                        temp_path = temp_file.name
                    tts.save(temp_path)

                    st.markdown("🎵 **Audio generado automáticamente:**")
                    st.audio(temp_path, format='audio/mp3')
                    st.success("¡Haz clic en el reproductor para escuchar el paso!")
        else:
            # Botón manual para escuchar el paso
            if st.button(f"🔊 Escuchar Paso {current_step + 1}", key=f"listen_step_{current_step}"):
                step_text = f"Paso {current_step + 1}: {step}"
                with st.spinner("Generando audio del paso..."):
                    # Crear audio solo para este paso
                    if 'selected_voice' in st.session_state and st.session_state.voices:
                        selected_voice = st.session_state.voices[st.session_state.selected_voice]
                        tts = gTTS(text=step_text, lang=selected_voice['lang'], tld=selected_voice['tld'], slow=False)
                        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as temp_file:
                            temp_path = temp_file.name
                        tts.save(temp_path)
                        st.audio(temp_path, format='audio/mp3')

        # Verificar si el paso tiene tiempo
        step_time = extract_time_from_step(step)
        if step_time:
            st.markdown(f"⏱️ **Este paso requiere {step_time} minutos**")

            col_timer1, col_timer2 = st.columns([2, 1])
            with col_timer1:
                if st.button(f"▶️ Iniciar Temporizador ({step_time} min)", key=f"auto_timer_{current_step}"):
                    countdown_timer(step_time, current_step + 1)
            with col_timer2:
                if st.button("⏸️ Personalizar Tiempo", key=f"custom_timer_{current_step}"):
                    custom_time = st.number_input(
                        f"Tiempo personalizado para el paso {current_step + 1} (minutos):",
                        min_value=1,
                        max_value=180,
                        value=step_time,
                        key=f"custom_time_{current_step}"
                    )
                    if st.button(f"▶️ Iniciar ({custom_time} min)", key=f"start_custom_{current_step}"):
                        countdown_timer(custom_time, current_step + 1)

        # Controles de navegación
        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("🔄 Repetir Paso", key=f"repeat_{current_step}"):
                # Reproducir el paso de nuevo
                step_text = f"Repitiendo paso {current_step + 1}: {step}"
                with st.spinner("Repitiendo paso..."):
                    if 'selected_voice' in st.session_state and st.session_state.voices:
                        selected_voice = st.session_state.voices[st.session_state.selected_voice]
                        tts = gTTS(text=step_text, lang=selected_voice['lang'], tld=selected_voice['tld'], slow=False)
                        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as temp_file:
                            temp_path = temp_file.name
                        tts.save(temp_path)
                        st.audio(temp_path, format='audio/mp3')

        with col2:
            if st.button("⏭️ Saltar Paso", key=f"skip_{current_step}"):
                chef_state['current_step'] += 1
                st.success(f"Paso {current_step + 1} saltado")
                time.sleep(0.5)  # Pequeña pausa para mostrar el mensaje
                st.rerun()

        with col3:
            if st.button("✅ Paso Completado", key=f"complete_{current_step}"):
                chef_state['current_step'] += 1
                st.success(f"¡Paso {current_step + 1} completado! 🎉")
                time.sleep(0.5)  # Pequeña pausa para mostrar el mensaje
                st.rerun()

    else:
        # Receta completada
        st.success("🎉 **¡FELICITACIONES!** Has completado todos los pasos de la receta.")
        st.balloons()

        if st.button("🏁 Finalizar Modo Chef"):
            chef_state['active'] = False
            st.rerun()

        if st.button("🔄 Reiniciar Receta"):
            chef_state['current_step'] = 0
            st.rerun()

def main():
    # --- Header Centrado ---
    with st.container():
        st.image("logo.png", width=200) # Logo centrado y con tamaño fijo
        st.title("Chef AI 🍳")
        st.subheader("Sube una foto de tus ingredientes y descubre una receta increíble.")
    
    st.divider()

    # Crear pestañas
    tab1, tab2 = st.tabs(["🍳 Generar Receta", "❤️ Mis Favoritos"])

    with tab1:
        # Selector de voz para TTS con gTTS
        if 'voices' not in st.session_state:
            # Voces disponibles en español con gTTS
            st.session_state.voices = [
                {'name': 'Español (España)', 'lang': 'es', 'tld': 'es'},
                {'name': 'Español (México)', 'lang': 'es', 'tld': 'com.mx'},
                {'name': 'Español (Argentina)', 'lang': 'es', 'tld': 'com.ar'},
                {'name': 'Español (Colombia)', 'lang': 'es', 'tld': 'com.co'},
                {'name': 'Español (Estados Unidos)', 'lang': 'es', 'tld': 'us'},
            ]
            st.session_state.selected_voice = 0  # Default to first voice
    
        voice_options = [f"{i+1}: {voice['name']}" for i, voice in enumerate(st.session_state.voices)]
        selected_voice_index = st.selectbox(
            "Selecciona la voz para leer en voz alta:",
            options=range(len(voice_options)),
            format_func=lambda x: voice_options[x],
            index=st.session_state.selected_voice
        )
        st.session_state.selected_voice = selected_voice_index
    
        # Configuración del modo chef
        if 'chef_auto_play' not in st.session_state:
            st.session_state.chef_auto_play = True
    
        st.session_state.chef_auto_play = st.checkbox(
            "🔊 Auto-reproducir pasos en Modo Chef Interactivo",
            value=st.session_state.chef_auto_play,
            help="Si está activado, el audio del paso se generará automáticamente cuando llegues a él"
        )
    
        # Botón para probar la voz seleccionada
        if st.button("Probar voz seleccionada"):
            with st.spinner("Generando muestra de voz..."):
                sample_path = sample_voice(selected_voice_index)
                st.audio(sample_path, format='audio/mp3')
                st.success("¡Escucha la muestra de voz arriba!")

        st.divider()

        # Opciones para capturar imagen
        st.subheader("📸 Captura tus Ingredientes")
    
        # Crear columnas para las opciones con el mismo tamaño
        col1, col2 = st.columns(2)
    
        with col1:
            with st.container():
                st.markdown("### 📁 Subir Imagen")
                st.markdown("**Opción recomendada para fotos guardadas**")
                uploaded_file = st.file_uploader(
                    "Arrastra y suelta una imagen aquí o haz clic para seleccionar",
                    type=["jpg", "png", "jpeg"],
                    help="Sube una foto existente de tus ingredientes",
                    key="file_uploader"
                )
                if uploaded_file is None:
                    st.info("💡 Selecciona una imagen de tu galería")
                    st.markdown("**Formatos soportados:** JPG, PNG, JPEG")
                    st.markdown("**Tamaño máximo recomendado:** 5MB")
                    st.markdown("**Consejo:** Usa fotos bien iluminadas para mejor detección")
                else:
                    st.success("✅ Imagen subida correctamente")
                    # Mostrar información del archivo
                    file_details = {
                        "Nombre": uploaded_file.name,
                        "Tamaño": f"{uploaded_file.size / 1024:.1f} KB",
                        "Tipo": uploaded_file.type
                    }
                    st.json(file_details)
    
        with col2:
            with st.container():
                st.markdown("### 📷 Tomar Foto")
                st.markdown("**Opción recomendada para capturas en tiempo real**")
                camera_file = st.camera_input(
                    "Captura una foto en tiempo real",
                    help="Usa tu cámara para tomar una foto de tus ingredientes",
                    key="camera_input"
                )
                if camera_file is None:
                    st.info("📸 Activa tu cámara para capturar ingredientes")
                    st.markdown("**Resolución recomendada:** HD (1280x720)")
                    st.markdown("**Iluminación:** Buena luz natural")
                    st.markdown("**Enfoque:** Ingredientes claramente visibles")
                else:
                    st.success("📷 Foto capturada correctamente")
                    # Mostrar información de la captura
                    capture_details = {
                        "Tipo": "Captura de cámara",
                        "Estado": "Lista para procesar",
                        "Recomendación": "Imagen fresca para mejor análisis"
                    }
                    st.json(capture_details)
    
        # Determinar qué imagen usar
        if camera_file is not None:
            # Priorizar la foto tomada con la cámara
            image_file = camera_file
            st.success("📷 Foto capturada con la cámara")
        elif uploaded_file is not None:
            # Usar archivo subido
            image_file = uploaded_file
            st.success("📁 Imagen subida correctamente")
        else:
            image_file = None
            st.info("👆 Elige una opción para capturar o subir una imagen de tus ingredientes")

        meal_type = st.selectbox(
            "¿Para qué comida buscas una receta?",
            ("Desayuno", "Almuerzo", "Cena", "Postre", "Snack")
        )

        dietary_restrictions = st.multiselect(
            "¿Tienes alguna restricción dietética?",
            ["Vegano", "Vegetariano", "Sin gluten", "Sin lactosa", "Bajo en carbohidratos", "Bajo en calorías", "Sin azúcar", "Kosher", "Halal"],
            help="Selecciona todas las restricciones que apliquen. La receta se adaptará automáticamente."
        )

        # Vista previa de la imagen seleccionada
        if image_file is not None:
            st.markdown("### 👀 Vista Previa")
            preview_image = Image.open(image_file)
            st.image(preview_image, caption="Imagen de ingredientes", width=300)
    
        submit_button = st.button("Generar Receta")
    
        if submit_button and image_file is not None:
            image = Image.open(image_file)

            with st.spinner("Creando una receta única para ti... 👨‍🍳"):
                try:
                    # 1. Generar la receta estructurada
                    recipe_data = utils.get_structured_recipe(image, meal_type, dietary_restrictions)

                    if recipe_data:
                        # Almacenar la receta en session_state
                        st.session_state.recipe_data = recipe_data
                    else:
                        st.error("No se pudo generar una receta. La respuesta de la IA no fue válida. Inténtalo de nuevo.")
                except Exception as e:
                    st.error(f"Ocurrió un error inesperado: {e}")
        elif submit_button and image_file is None:
            st.warning("Por favor, captura una foto o sube una imagen de tus ingredientes primero.")

        # Mostrar la receta si existe en session_state
        if 'recipe_data' in st.session_state:
            recipe_data = st.session_state.recipe_data

            # 2. Obtener una imagen para la receta
            recipe_image_url = utils.get_recipe_image(recipe_data["recipe_name"])

            # --- Mostrar la receta con el nuevo diseño vertical ---

            # Imagen del plato
            if recipe_image_url:
                st.image(recipe_image_url, caption=recipe_data["recipe_name"], width='stretch')

            # Título y descripción
            st.header(recipe_data["recipe_name"])
            st.write(recipe_data["description"])

            # Metadatos de la receta
            meta_cols = st.columns(5)
            with meta_cols[0]:
                st.info(f"**Prep:**\n{recipe_data['prep_time']}")
            with meta_cols[1]:
                st.info(f"**Cook:**\n{recipe_data['cook_time']}")
            with meta_cols[2]:
                st.info(f"**Servings:**\n{recipe_data['servings']}")
            with meta_cols[3]:
                st.info(f"**Category:**\n{recipe_data['category']}")
            with meta_cols[4]:
                st.success(f"**{recipe_data['difficulty']}**")

            st.divider()

            # Ingredientes
            st.subheader("🛒 Ingredientes")
            for ing in recipe_data["recipe_ingredients"]:
                st.checkbox(f"**{ing['quantity']}** {ing['name']}")

            st.divider()

            # Instrucciones
            st.subheader("👨‍🍳 Instrucciones")
            for i, step in enumerate(recipe_data["instructions"]):
                st.markdown(f"**Paso {i+1}:** {step}")
    
                # Verificar si el paso menciona un tiempo
                step_time = extract_time_from_step(step)
                if step_time:
                    timer_key = f"timer_step_{i}"
                    if st.button(f"⏱️ Iniciar Temporizador ({step_time} min)", key=timer_key):
                        countdown_timer(step_time, i+1)

            st.divider()

            # Consejos y Beneficios
            if recipe_data.get("pro_tips"):
                st.subheader("💡 Pro Tips")
                for tip in recipe_data["pro_tips"]:
                    st.markdown(f"• {tip}")

            if recipe_data.get("nutritional_benefits"):
                st.subheader("🥗 Beneficios Nutricionales")
                for benefit in recipe_data["nutritional_benefits"]:
                    st.markdown(f"• {benefit}")

            st.divider()

            # Botones de acción
            col1, col2, col3 = st.columns(3)
    
            with col1:
                tts_button = st.button("🔊 Leer en voz alta")
                if tts_button:
                    with st.spinner("Generando audio..."):
                        audio_path = text_to_speech(recipe_data)
                        st.audio(audio_path, format='audio/mp3')
    
            with col2:
                chef_button = st.button("👨‍🍳 Modo Chef Interactivo")
                if chef_button:
                    # Inicializar estado del modo chef
                    if 'chef_mode' not in st.session_state:
                        st.session_state.chef_mode = {
                            'active': True,
                            'current_step': 0,
                            'total_steps': len(recipe_data['instructions'])
                        }
                    else:
                        st.session_state.chef_mode['active'] = True
                        st.session_state.chef_mode['current_step'] = 0
                    st.rerun()
    
            with col3:
                # Inicializar lista de favoritos si no existe
                if 'favorites' not in st.session_state:
                    st.session_state.favorites = []
    
                # Verificar si la receta ya está en favoritos
                is_favorite = any(fav['recipe_name'] == recipe_data['recipe_name'] for fav in st.session_state.favorites)
    
                if is_favorite:
                    if st.button("❤️ Quitar de Favoritos"):
                        st.session_state.favorites = [fav for fav in st.session_state.favorites if fav['recipe_name'] != recipe_data['recipe_name']]
                        st.success("Receta eliminada de favoritos")
                        st.rerun()
                else:
                    if st.button("🤍 Guardar en Favoritos"):
                        st.session_state.favorites.append(recipe_data)
                        st.success("Receta guardada en favoritos")
                        st.rerun()

        # Modo Chef Interactivo
        if 'chef_mode' in st.session_state and st.session_state.chef_mode.get('active', False):
            interactive_chef_mode(recipe_data)
    
        with tab2:
            st.header("❤️ Tus Recetas Favoritas")
    
            if 'favorites' not in st.session_state or not st.session_state.favorites:
                st.info("🤷‍♀️ Aún no tienes recetas favoritas. ¡Guarda algunas recetas deliciosas para verlas aquí!")
            else:
                st.success(f"Tienes {len(st.session_state.favorites)} receta(s) favorita(s)")
    
                for i, recipe in enumerate(st.session_state.favorites):
                    with st.expander(f"🍽️ {recipe['recipe_name']}", expanded=False):
                        # Mostrar imagen si existe
                        if recipe.get('image_url'):
                            st.image(recipe['image_url'], width=200)
    
                        st.write(f"**Descripción:** {recipe['description']}")
    
                        # Metadatos
                        meta_cols = st.columns(4)
                        with meta_cols[0]:
                            st.info(f"⏱️ {recipe['prep_time']} prep")
                        with meta_cols[1]:
                            st.info(f"🔥 {recipe['cook_time']} cook")
                        with meta_cols[2]:
                            st.info(f"🍽️ {recipe['servings']} porciones")
                        with meta_cols[3]:
                            st.success(f"📊 {recipe['difficulty']}")
    
                        # Ingredientes
                        st.subheader("🛒 Ingredientes")
                        for ing in recipe["recipe_ingredients"]:
                            st.markdown(f"• **{ing['quantity']}** {ing['name']}")
    
                        # Instrucciones
                        st.subheader("👨‍🍳 Instrucciones")
                        for j, step in enumerate(recipe["instructions"]):
                            st.markdown(f"**{j+1}.** {step}")
    
                        # Botón para leer en voz alta desde favoritos
                        if st.button(f"🔊 Leer '{recipe['recipe_name']}' en voz alta", key=f"tts_fav_{i}"):
                            with st.spinner("Generando audio..."):
                                audio_path = text_to_speech(recipe)
                                st.audio(audio_path, format='audio/mp3')
    
                        # Botón para quitar de favoritos
                        if st.button(f"❌ Quitar de favoritos", key=f"remove_fav_{i}"):
                            st.session_state.favorites.pop(i)
                            st.success("Receta eliminada de favoritos")
                            st.rerun()

def sample_voice(voice_index):
    """Genera una muestra de audio para la voz seleccionada usando gTTS"""
    sample_text = "¡Hola chef! Soy tu compañera perfecta en la cocina. Juntos crearemos platos deliciosos. ¡Comencemos esta aventura culinaria!"

    if st.session_state.voices:
        selected_voice = st.session_state.voices[voice_index]
        tts = gTTS(text=sample_text, lang=selected_voice['lang'], tld=selected_voice['tld'], slow=False)

        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as temp_file:
            temp_path = temp_file.name

        tts.save(temp_path)
        return temp_path

def text_to_speech(recipe_data):
    # Compilar el texto de la receta
    text = f"Receta: {recipe_data['recipe_name']}. {recipe_data['description']}. "

    text += "Ingredientes: "
    for ing in recipe_data["recipe_ingredients"]:
        text += f"{ing['quantity']} {ing['name']}. "

    text += "Instrucciones: "
    for i, step in enumerate(recipe_data["instructions"]):
        text += f"Paso {i+1}: {step}. "

    if recipe_data.get("pro_tips"):
        text += "Consejos profesionales: "
        for tip in recipe_data["pro_tips"]:
            text += f"{tip}. "

    if recipe_data.get("nutritional_benefits"):
        text += "Beneficios nutricionales: "
        for benefit in recipe_data["nutritional_benefits"]:
            text += f"{benefit}. "

    # Generar audio con gTTS
    if 'selected_voice' in st.session_state and st.session_state.voices:
        selected_voice = st.session_state.voices[st.session_state.selected_voice]
        tts = gTTS(text=text, lang=selected_voice['lang'], tld=selected_voice['tld'], slow=False)

        # Crear archivo temporal
        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as temp_file:
            temp_path = temp_file.name

        tts.save(temp_path)
        return temp_path

if __name__ == "__main__":
    main()