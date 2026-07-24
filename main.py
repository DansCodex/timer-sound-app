import os
import numpy as np
from scipy.io import wavfile
from nicegui import ui

# --- AUDIO GENERATION ENGINE ---
def generate_binaural_file(total_seconds, left_freq=400, right_freq=440, sample_rate=44100):
    """Generates a stereo WAV file matching the exact timer duration in seconds."""
    filename = f"binaural_{total_seconds}s.wav"
    
    if not os.path.exists(filename):
        ui.notify(f"Generating audio file for {total_seconds} seconds... Please wait.", type='info')
        
        t = np.linspace(0, total_seconds, int(sample_rate * total_seconds), endpoint=False)
        
        left_channel = np.sin(2 * np.pi * left_freq * t)
        right_channel = np.sin(2 * np.pi * right_freq * t)
        
        stereo_audio = np.vstack((left_channel, right_channel)).T
        stereo_audio = (stereo_audio * 32767).astype(np.int16)
        
        wavfile.write(filename, sample_rate, stereo_audio)
        ui.notify("Audio generated successfully!", type='positive')
        
    return filename

# --- STATE VARIABLES ---
app_state = {"time_left": 1500, "active": False, "set_total_seconds": 1500} 

# --- UI LAYOUT & LOGIC ---
ui.colors(primary='#6e0dd0')

# Hide number arrows globally
ui.add_css('''
    input[type=number]::-webkit-outer-spin-button,
    input[type=number]::-webkit-inner-spin-button {
        -webkit-appearance: none;
        margin: 0;
    }
    input[type=number] {
        -moz-appearance: textfield;
    }
''')

with ui.card().classes('w-96 mx-auto my-12 p-6 items-center shadow-lg'):
    ui.label('Focus Timer & Binaural Beats').classes('text-2xl font-bold text-gray-700')
    
    initial_audio_file = generate_binaural_file(app_state["set_total_seconds"])
    audio_player = ui.audio(initial_audio_file).classes('hidden')

    # --- EDITABLE TIMER LOGIC ---
    with ui.row().classes('items-center justify-center my-4 no-wrap gap-1'):
        
        # 1. Minutes UI (Label & Input)
        min_label = ui.label() \
            .classes('w-20 text-right text-5xl font-mono text-primary cursor-pointer hover:opacity-70 transition-opacity') \
            .tooltip('Click to edit minutes')
            
        # FIXED: Added raw JS 'oninput' to restrict typing to 3 digits maximum
        min_input = ui.number(min=0, format='%02.0f') \
            .classes('w-20 text-5xl font-mono text-primary hidden') \
            .props('borderless input-class="text-right" hide-bottom-space oninput="if(this.value.length > 3) this.value = this.value.slice(0, 3);"')

        # 2. Static Colon
        ui.label(':').classes('text-5xl font-mono text-primary mb-1')

        # 3. Seconds UI (Label & Input)
        sec_label = ui.label() \
            .classes('w-20 text-left text-5xl font-mono text-primary cursor-pointer hover:opacity-70 transition-opacity') \
            .tooltip('Click to edit seconds')
            
        # FIXED: Added raw JS 'oninput' to restrict typing to 2 digits maximum
        sec_input = ui.number(min=0, max=59, format='%02.0f') \
            .classes('w-20 text-5xl font-mono text-primary hidden') \
            .props('borderless input-class="text-left" hide-bottom-space oninput="if(this.value.length > 2) this.value = this.value.slice(0, 2);"')

    def update_displays():
        """Updates the labels with the current time_left state."""
        mins, secs = divmod(app_state["time_left"], 60)
        min_label.set_text(f"{mins:02d}")
        sec_label.set_text(f"{secs:02d}")

    # Set initial text
    update_displays()

    def sync_inputs():
        """Ensures inputs have the current set time before editing."""
        mins, secs = divmod(app_state["set_total_seconds"], 60)
        min_input.value = mins
        sec_input.value = secs

    def start_edit_min():
        if not app_state["active"]:
            sync_inputs()
            min_label.classes('hidden')
            min_input.classes(remove='hidden')
            min_input.run_method('focus')

    def start_edit_sec():
        if not app_state["active"]:
            sync_inputs()
            sec_label.classes('hidden')
            sec_input.classes(remove='hidden')
            sec_input.run_method('focus')

    def finish_edit(e=None):
        # Default to 0 if the user deletes all text in the box
        m_val = int(min_input.value) if min_input.value is not None else 0
        s_val = int(sec_input.value) if sec_input.value is not None else 0
        
        new_total_secs = (m_val * 60) + s_val
        
        # HARD CAP TO PREVENT RAM CRASHES
        MAX_SECONDS = 120 * 60 # 2 hours
        if new_total_secs > MAX_SECONDS:
            ui.notify(f"Duration capped at 2 hours to protect memory!", type='warning')
            new_total_secs = MAX_SECONDS
            
        # Prevent setting a 0-second timer
        if new_total_secs <= 0:
            new_total_secs = 1

        # Only process if the time actually changed
        if new_total_secs != app_state["set_total_seconds"]:
            app_state["set_total_seconds"] = new_total_secs
            app_state["time_left"] = new_total_secs
            
            new_file = generate_binaural_file(new_total_secs)
            audio_player.source = new_file
            audio_player.update() 
        
        # Hide inputs, show labels, and update values
        min_input.classes('hidden')
        min_label.classes(remove='hidden')
        sec_input.classes('hidden')
        sec_label.classes(remove='hidden')
        
        update_displays()

    min_label.on('click', start_edit_min)
    sec_label.on('click', start_edit_sec)
    
    # Save edits on Enter key or clicking away (blur)
    min_input.on('keyup.enter', finish_edit)
    min_input.on('blur', finish_edit)
    sec_input.on('keyup.enter', finish_edit)
    sec_input.on('blur', finish_edit)
    # ---------------------------------

    def tick():
        if app_state["active"] and app_state["time_left"] > 0:
            app_state["time_left"] -= 1
            update_displays()
            if app_state["time_left"] == 0:
                app_state["active"] = False
                audio_player.pause()
                ui.notify("Time's up! Take a break.", type='positive')

    ui.timer(1.0, tick)

    # --- BUTTON LOGIC AND UI --- 

    def toggle_timer():
        app_state["active"] = not app_state["active"]
        if app_state["active"]:
            btn.set_text("Pause")
            audio_player.play()
        else:
            btn.set_text("Start")
            audio_player.pause()

    def reset_timer():
        app_state["active"] = False
        app_state["time_left"] = app_state["set_total_seconds"]
        update_displays()
        btn.set_text("Start")
        audio_player.pause()

    with ui.row():
        btn = ui.button('Start', on_click=toggle_timer).props('size=lg')
        ui.button('Reset', on_click=reset_timer, color='grey').props('size=lg')

ui.run(title="Focus Space", port=int(os.environ.get('PORT', 8080)))