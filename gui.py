import customtkinter as ctk
import pyautogui
import time
import random
import pytesseract
from PIL import Image, ImageTk
import threading
import sys
import tkinter as tk
from tkinter import messagebox
from collections import deque
from datetime import datetime
import platform
import os
# Discord notification import
from discord_notify import send_discord_notification

# Configure pytesseract path based on operating system
system = platform.system()
if system == "Windows":
    pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
elif system == "Darwin":  # macOS
    pytesseract.pytesseract.tesseract_cmd = '/usr/local/bin/tesseract'
else:  # Linux or other
    pytesseract.pytesseract.tesseract_cmd = '/usr/bin/tesseract'

class SelectionOverlay:
    """Overlay window for pixel selection that stays on top"""
    def __init__(self, parent, selection_type, callback):
        self.parent = parent
        self.selection_type = selection_type
        self.callback = callback
        
        # Create overlay window
        self.overlay = ctk.CTkToplevel(parent)
        self.overlay.title("Selection Overlay")
        self.overlay.geometry("400x200")
        self.overlay.attributes('-topmost', True)  # Keep on top
        self.overlay.attributes('-alpha', 0.95)  # Slightly transparent
        self.overlay.protocol("WM_DELETE_WINDOW", self.cancel)
        
        # Center the overlay
        self.overlay.update_idletasks()
        x = (self.overlay.winfo_screenwidth() // 2) - (400 // 2)
        y = (self.overlay.winfo_screenheight() // 2) - (200 // 2)
        self.overlay.geometry(f'400x200+{x}+{y}')
        
        # Instructions based on selection type
        if selection_type == "text_region":
            instruction_text = "TEXT REGION SELECTION\n\n1. Move mouse to TOP-LEFT corner\n2. Wait for countdown\n3. Move to BOTTOM-RIGHT corner\n4. Wait for countdown"
        else:
            instruction_text = "BATTLE PIXEL SELECTION\n\n1. Move mouse to RED battle indicator\n2. Wait for countdown\n3. Pixel will be captured automatically"
        
        self.label = ctk.CTkLabel(
            self.overlay,
            text=instruction_text,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.label.pack(pady=20)
        
        self.countdown_label = ctk.CTkLabel(
            self.overlay,
            text="Get ready...",
            font=ctk.CTkFont(size=16)
        )
        self.countdown_label.pack(pady=10)
        
        self.status_label = ctk.CTkLabel(
            self.overlay,
            text="",
            font=ctk.CTkFont(size=12)
        )
        self.status_label.pack(pady=10)
        
        self.cancel_btn = ctk.CTkButton(
            self.overlay,
            text="Cancel",
            command=self.cancel,
            fg_color="red",
            hover_color="dark red"
        )
        self.cancel_btn.pack(pady=10)
        
        self.is_active = True
        self.start_selection()
    
    def start_selection(self):
        """Start the selection process"""
        if self.selection_type == "text_region":
            self.select_text_region()
        else:
            self.select_battle_pixel()
    
    def select_text_region(self):
        """Handle text region selection with overlay visible"""
        def countdown_and_capture():
            try:
                # First point
                self.countdown_label.configure(text="Move to TOP-LEFT corner...")
                for i in range(3, 0, -1):
                    self.countdown_label.configure(text=f"Capturing TOP-LEFT in {i}...")
                    time.sleep(1)
                
                x1, y1 = pyautogui.position()
                self.status_label.configure(text=f"TOP-LEFT: ({x1}, {y1})")
                time.sleep(1)
                
                # Second point
                self.countdown_label.configure(text="Move to BOTTOM-RIGHT corner...")
                for i in range(3, 0, -1):
                    self.countdown_label.configure(text=f"Capturing BOTTOM-RIGHT in {i}...")
                    time.sleep(1)
                
                x2, y2 = pyautogui.position()
                self.status_label.configure(text=f"BOTTOM-RIGHT: ({x2}, {y2})")
                
                # Calculate region
                left = min(x1, x2)
                top = min(y1, y2)
                width = abs(x2 - x1)
                height = abs(y2 - y1)
                
                if width < 10 or height < 10:
                    self.status_label.configure(text="❌ Region too small! Try again.", text_color="red")
                    time.sleep(2)
                    self.cancel()
                    return
                
                self.status_label.configure(text=f"✅ Region: ({left}, {top}, {width}x{height})", text_color="green")
                time.sleep(1.5)
                
                # Call callback with result
                self.callback(True, (left, top, width, height))
                self.overlay.destroy()
                
            except Exception as e:
                self.status_label.configure(text=f"❌ Error: {e}", text_color="red")
                time.sleep(2)
                self.cancel()
        
        # Run in thread to keep GUI responsive
        thread = threading.Thread(target=countdown_and_capture)
        thread.daemon = True
        thread.start()
    
    def select_battle_pixel(self):
        """Handle battle pixel selection with overlay visible"""
        def countdown_and_capture():
            try:
                self.countdown_label.configure(text="Move mouse to RED battle indicator...")
                for i in range(3, 0, -1):
                    self.countdown_label.configure(text=f"Capturing in {i}...")
                    time.sleep(1)
                
                x, y = pyautogui.position()
                color = pyautogui.pixel(x, y)
                
                self.status_label.configure(text=f"Pixel: ({x}, {y}) - RGB{color}")
                
                # Verify it's red-ish
                if color[0] > 150 and color[1] < 100 and color[2] < 100:
                    self.status_label.configure(text="✅ Good red pixel detected!", text_color="green")
                else:
                    self.status_label.configure(text="⚠️ Warning: Color doesn't look very red!", text_color="orange")
                
                time.sleep(2)
                
                # Call callback with result
                self.callback(True, (x, y, color))
                self.overlay.destroy()
                
            except Exception as e:
                self.status_label.configure(text=f"❌ Error: {e}", text_color="red")
                time.sleep(2)
                self.cancel()
        
        # Run in thread to keep GUI responsive
        thread = threading.Thread(target=countdown_and_capture)
        thread.daemon = True
        thread.start()
    
    def cancel(self):
        """Cancel the selection"""
        self.callback(False, None)
        self.overlay.destroy()

class PokemonHuntGUI:
    def __init__(self):
        # Discord webhook URL (set your webhook URL here)
        self.discord_webhook_url = "https://discord.com/api/webhooks/1480662023422611659/UlyrkaHtoeKBrWm1f93IA2opvfo7vpJF4FBdGCYpdgPn31I-q1NCWQksTGvj6nA8IggA"  # Replace with your actual webhook URL
        self.window = ctk.CTk()
        self.window.title("Pokémon Hunter")
        self.window.geometry("700x700")
        
        # Set theme
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Variables
        self.pokemon_to_hunt = ctk.StringVar(value="dialga")
        self.text_region = None
        self.battle_pixel = None
        self.battle_color = None
        self.is_hunting = False
        self.hunt_thread = None
        self.selection_mode = None
        self.movement_mode = tk.StringVar(value="leftright")  # Default movement mode
        
        # Encounter tracking
        self.encounter_count = 0
        self.session_start_time = None
        self.last_text_detected = ""
        self.text_history = deque(maxlen=10)  # Store last 10 detected texts
        
        # Create GUI elements
        self.create_widgets()
        
        # Check Tesseract availability
        #self.check_tesseract_available()
        
    def create_widgets(self):
        # Title
        title = ctk.CTkLabel(
            self.window, 
            text="Pokémon Revolution Online - Hunter Bot",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        title.pack(pady=20)
        
        # Pokemon selection frame
        pokemon_frame = ctk.CTkFrame(self.window)
        pokemon_frame.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(
            pokemon_frame,
            text="Pokémon to hunt:",
            font=ctk.CTkFont(size=14)
        ).pack(side="left", padx=10)
        
        self.pokemon_entry = ctk.CTkEntry(
            pokemon_frame,
            textvariable=self.pokemon_to_hunt,
            width=200,
            placeholder_text="Enter Pokémon name"
        )
        self.pokemon_entry.pack(side="left", padx=10)
        
        # Checkbox frame
        checkbox_frame = ctk.CTkFrame(self.window)
        checkbox_frame.pack(pady=10, padx=20, fill="x")
        
        # Event Pokemon checkbox (checked, uncheckable)
        self.event_checkbox = ctk.CTkCheckBox(
            checkbox_frame,
            text="Event Pokémon",
            state="disabled"  # Disabled to prevent unchecking
        )
        self.event_checkbox.pack(side="left", padx=20)
        self.event_checkbox.select()  # Checked by default
        
        # Shiny checkbox (checked, uncheckable)
        self.shiny_checkbox = ctk.CTkCheckBox(
            checkbox_frame,
            text="Shiny",
            state="disabled"  # Disabled to prevent unchecking
        )
        self.shiny_checkbox.pack(side="left", padx=20)
        self.shiny_checkbox.select()  # Checked by default
        
        # Movement mode radio buttons
        movement_frame = ctk.CTkFrame(self.window)
        movement_frame.pack(pady=10, padx=20, fill="x")
        ctk.CTkLabel(
            movement_frame,
            text="Movement Mode:",
            font=ctk.CTkFont(size=14)
        ).pack(side="left", padx=10)
        self.left_right_radio = ctk.CTkRadioButton(
            movement_frame,
            text="LEFT/RIGHT (A/D)",
            variable=self.movement_mode,
            value="leftright"
        )
        self.left_right_radio.pack(side="left", padx=10)
        self.up_down_radio = ctk.CTkRadioButton(
            movement_frame,
            text="UP/DOWN (W/S)",
            variable=self.movement_mode,
            value="updown"
        )
        self.up_down_radio.pack(side="left", padx=10)
        
        # Detection setup frame
        setup_frame = ctk.CTkFrame(self.window)
        setup_frame.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(
            setup_frame,
            text="1. Setup Detection Points",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=10)
        
        # ...existing code...
        
        # Buttons for setup
        button_frame1 = ctk.CTkFrame(setup_frame)
        button_frame1.pack(pady=10)
        
        self.text_region_btn = ctk.CTkButton(
            button_frame1,
            text="Set Text Region",
            command=self.start_text_region_selection,
            width=150
        )
        self.text_region_btn.pack(side="left", padx=5)
        
        self.battle_pixel_btn = ctk.CTkButton(
            button_frame1,
            text="Set Battle Indicator",
            command=self.start_battle_pixel_selection,
            width=150
        )
        self.battle_pixel_btn.pack(side="left", padx=5)
        
        # Status labels for setup
        self.text_region_label = ctk.CTkLabel(
            setup_frame,
            text="Text Region: Not set",
            text_color="red"
        )
        self.text_region_label.pack()
        
        self.battle_pixel_label = ctk.CTkLabel(
            setup_frame,
            text="Battle Pixel: Not set",
            text_color="red"
        )
        self.battle_pixel_label.pack()
        
        # Control frame
        control_frame = ctk.CTkFrame(self.window)
        control_frame.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(
            control_frame,
            text="2. Start Hunting",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=10)
        
        # Start/Stop buttons
        button_frame2 = ctk.CTkFrame(control_frame)
        button_frame2.pack(pady=10)
        
        self.start_btn = ctk.CTkButton(
            button_frame2,
            text="Start Hunting",
            command=self.start_hunting,
            width=150,
            state="disabled",
            fg_color="green",
            hover_color="dark green"
        )
        self.start_btn.pack(side="left", padx=5)
        
        self.stop_btn = ctk.CTkButton(
            button_frame2,
            text="Stop Hunting",
            command=self.stop_hunting,
            width=150,
            state="disabled",
            fg_color="red",
            hover_color="dark red"
        )
        self.stop_btn.pack(side="left", padx=5)
        
        # Encounter counter frame
        counter_frame = ctk.CTkFrame(self.window)
        counter_frame.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(
            counter_frame,
            text="Encounter Statistics",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=5)
        
        # Counter display
        counter_display = ctk.CTkFrame(counter_frame)
        counter_display.pack(pady=5, padx=10, fill="x")
        
        self.encounter_label = ctk.CTkLabel(
            counter_display,
            text="Total Encounters: 0",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.encounter_label.pack(side="left", padx=20)
        
        self.session_time_label = ctk.CTkLabel(
            counter_display,
            text="Session Time: 00:00:00",
            font=ctk.CTkFont(size=14)
        )
        self.session_time_label.pack(side="right", padx=20)
        
        # Encounter rate
        self.rate_label = ctk.CTkLabel(
            counter_frame,
            text="Encounter Rate: 0/min",
            font=ctk.CTkFont(size=14)
        )
        self.rate_label.pack(pady=5)
        
        # Text detection display
        text_display_frame = ctk.CTkFrame(self.window)
        text_display_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        ctk.CTkLabel(
            text_display_frame,
            text="3. Text Detection Monitor",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=5)
        
        # Current text detection
        current_text_frame = ctk.CTkFrame(text_display_frame)
        current_text_frame.pack(pady=5, padx=10, fill="x")
        
        ctk.CTkLabel(
            current_text_frame,
            text="Current Text:",
            font=ctk.CTkFont(size=12)
        ).pack(anchor="w", padx=5)
        
        self.current_text_label = ctk.CTkLabel(
            current_text_frame,
            text="No text detected yet",
            font=ctk.CTkFont(size=14),
            wraplength=600
        )
        self.current_text_label.pack(pady=5, padx=10, anchor="w")
        
        # Text history
        history_frame = ctk.CTkFrame(text_display_frame)
        history_frame.pack(pady=10, padx=10, fill="both", expand=True)
        
        ctk.CTkLabel(
            history_frame,
            text="Detection History:",
            font=ctk.CTkFont(size=12)
        ).pack(anchor="w", padx=5)
        
        # Create scrollable text history
        self.history_text = ctk.CTkTextbox(history_frame, height=120)
        self.history_text.pack(pady=5, padx=5, fill="both", expand=True)
        
        # Manual test button
        test_frame = ctk.CTkFrame(text_display_frame)
        test_frame.pack(pady=5, padx=10, fill="x")
        
        self.test_ocr_btn = ctk.CTkButton(
            test_frame,
            text="Test OCR Now",
            command=self.test_ocr,
            width=120
        )
        self.test_ocr_btn.pack(side="left", padx=5)
        
        self.clear_history_btn = ctk.CTkButton(
            test_frame,
            text="Clear History",
            command=self.clear_history,
            width=120
        )
        self.clear_history_btn.pack(side="left", padx=5)
        
        # Status display
        status_frame = ctk.CTkFrame(self.window)
        status_frame.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(
            status_frame,
            text="Status Log",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(pady=5)
        
        self.status_text = ctk.CTkTextbox(status_frame, height=100)
        self.status_text.pack(pady=5, padx=10, fill="x")
        
        # Hotkey info
        hotkey_label = ctk.CTkLabel(
            status_frame,
            text="Press F6 to stop hunting",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        hotkey_label.pack(pady=5)
        
        # Bind F6 to stop hunting
        self.window.bind('<F6>', lambda e: self.stop_hunting())
        
        # Start session time update timer
        self.update_session_time()
        
    def update_session_time(self):
        """Update the session time display"""
        if self.session_start_time and self.is_hunting:
            elapsed = time.time() - self.session_start_time
            hours = int(elapsed // 3600)
            minutes = int((elapsed % 3600) // 60)
            seconds = int(elapsed % 60)
            self.session_time_label.configure(text=f"Session Time: {hours:02d}:{minutes:02d}:{seconds:02d}")
            
            # Update encounter rate
            if elapsed > 0:
                rate = (self.encounter_count / elapsed) * 60  # Encounters per minute
                self.rate_label.configure(text=f"Encounter Rate: {rate:.1f}/min")
        
        # Schedule next update
        self.window.after(1000, self.update_session_time)
    
    def update_status(self, message):
        """Update status textbox"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.status_text.insert("end", f"[{timestamp}] {message}\n")
        self.status_text.see("end")
        self.window.update()
    
    def update_text_display(self, text):
        """Update the text detection display"""
        if text and text != self.last_text_detected:
            self.last_text_detected = text
            self.current_text_label.configure(text=f"'{text}'")
            
            # Add to history with timestamp
            timestamp = datetime.now().strftime("%H:%M:%S")
            self.text_history.appendleft(f"[{timestamp}] {text}")
            
            # Update history display
            self.history_text.delete("1.0", "end")
            for entry in self.text_history:
                self.history_text.insert("1.0", entry + "\n")
    
    def clear_history(self):
        """Clear text detection history"""
        self.text_history.clear()
        self.history_text.delete("1.0", "end")
        self.current_text_label.configure(text="No text detected yet")
        self.last_text_detected = ""
        self.update_status("Text history cleared")
    
    def test_ocr(self):
        """Test OCR on the text region"""
        if not self.text_region:
            messagebox.showerror("Error", "Please set text region first!")
            return
        
        try:
            self.update_status("Testing OCR...")
            screenshot = pyautogui.screenshot(region=self.text_region)
            screenshot = screenshot.convert('L')
            text = pytesseract.image_to_string(screenshot).strip()
            
            if text:
                self.update_text_display(text)
                self.update_status(f"OCR Test Result: '{text}'")
            else:
                self.update_status("No text detected in region")
                
        except Exception as e:
            self.update_status(f"OCR Test Error: {e}")
    
    def start_text_region_selection(self):
        """Start the text region selection process with overlay"""
        self.update_status("Opening text region selection overlay...")
        SelectionOverlay(self.window, "text_region", self.text_region_callback)
    
    def text_region_callback(self, success, result):
        """Callback from text region selection overlay"""
        if success:
            left, top, width, height = result
            self.text_region = (left, top, width, height)
            self.text_region_label.configure(
                text=f"Text Region: ({left}, {top}, {width}x{height})",
                text_color="green"
            )
            self.update_status(f"✅ Text region set: {self.text_region}")
            self.check_setup_complete()
        else:
            self.update_status("Text region selection cancelled")
    
    def start_battle_pixel_selection(self):
        """Start the battle pixel selection process with overlay"""
        self.update_status("Opening battle pixel selection overlay...")
        SelectionOverlay(self.window, "battle_pixel", self.battle_pixel_callback)
    
    def battle_pixel_callback(self, success, result):
        """Callback from battle pixel selection overlay"""
        if success:
            x, y, color = result
            self.battle_pixel = (x, y)
            self.battle_color = color
            
            self.battle_pixel_label.configure(
                text=f"Battle Pixel: ({x}, {y}) - RGB{color}",
                text_color="green"
            )
            self.update_status(f"✅ Battle pixel set at ({x}, {y}) with color {color}")
            self.check_setup_complete()
        else:
            self.update_status("Battle pixel selection cancelled")
    
    def check_setup_complete(self):
        """Check if both setup steps are complete"""
        if self.text_region and self.battle_pixel:
            self.start_btn.configure(state="normal")
            self.update_status("✅ SETUP COMPLETE! You can now start hunting.")
    
    def start_hunting(self):
        """Start the hunting process in a separate thread"""
        if not self.text_region or not self.battle_pixel:
            messagebox.showerror("Error", "Please complete setup first!")
            return
        
        # Confirm with user
        result = messagebox.askyesno(
            "Start Hunting", 
            f"Ready to hunt for {self.pokemon_to_hunt.get()}!\n\n"
            f"Text Region: {self.text_region}\n"
            f"Battle Pixel: {self.battle_pixel}\n\n"
            f"Event Pokémon: {'✓' if self.event_checkbox.get() else '✗'}\n"
            f"Shiny: {'✓' if self.shiny_checkbox.get() else '✗'}\n\n"
            "Make sure your game window is active and visible.\n"
            "Press F6 to stop at any time.\n\n"
            "Start hunting?"
        )
        
        if not result:
            return
        
        self.is_hunting = True
        self.encounter_count = 0
        self.session_start_time = time.time()
        self.encounter_label.configure(text=f"Total Encounters: 0")
        self.clear_history()  # Clear history when starting new session
        
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.text_region_btn.configure(state="disabled")
        self.battle_pixel_btn.configure(state="disabled")
        self.test_ocr_btn.configure(state="disabled")
        
        self.update_status(f"🎯 Starting hunt for {self.pokemon_to_hunt.get()}...")
        self.update_status(f"Event: ✓, Shiny: ✓ (always checked)")
        self.update_status("Press F6 to stop")
        
        # Start hunting in a separate thread
        self.hunt_thread = threading.Thread(target=self.hunt_loop)
        self.hunt_thread.daemon = True
        self.hunt_thread.start()
    
    def stop_hunting(self, event=None):
        """Stop the hunting process"""
        if self.is_hunting:
            self.is_hunting = False
            self.start_btn.configure(state="normal")
            self.stop_btn.configure(state="disabled")
            self.text_region_btn.configure(state="normal")
            self.battle_pixel_btn.configure(state="normal")
            self.test_ocr_btn.configure(state="normal")
            
            # Calculate final session stats
            if self.session_start_time:
                elapsed = time.time() - self.session_start_time
                minutes = elapsed / 60
                if minutes > 0:
                    rate = self.encounter_count / minutes
                    self.update_status(f"📊 Session Summary: {self.encounter_count} encounters in {minutes:.1f} minutes ({rate:.1f}/min)")
            
            self.update_status("🛑 Hunting stopped.")
            
            # Release any pressed keys
            pyautogui.keyUp('d')
            pyautogui.keyUp('a')
            pyautogui.keyUp('w')
            pyautogui.keyUp('s')
            pyautogui.keyUp('4')
    
    def check_for_target(self):
        """Check if target Pokémon is detected"""
        try:
            # Take screenshot of the region
            screenshot = pyautogui.screenshot(region=self.text_region)
            
            # Convert to grayscale for better OCR
            screenshot = screenshot.convert('L')
            
            # Read text from the image
            text = pytesseract.image_to_string(screenshot).strip()
            
            if text:  # Only show if text was detected
                self.window.after(0, self.update_text_display, text)
                self.update_status(f"OCR: '{text}'")
            
            # Check if target is in the detected text
            target = self.pokemon_to_hunt.get().lower()
            if target and text and target in text.lower():
                self.update_status(f"🚨 TARGET FOUND: {self.pokemon_to_hunt.get()}!")
                return True
            
            return False
            
        except Exception as e:
            error_msg = str(e)
            if "tesseract" in error_msg.lower() or "not found" in error_msg.lower():
                self.update_status(f"⚠️ Tesseract not found! Install from: https://github.com/UB-Mannheim/tesseract/wiki")
            else:
                self.update_status(f"OCR Error: {e}")
            return False
    
    def hunt_loop(self):
        """Main hunting loop"""
        try:
            while self.is_hunting:
                # Check for target at start of loop
                if self.check_for_target():
                    self.window.after(0, self.target_found)
                    return
                
                # Phase 1: Move until battle indicator appears
                battle_found = False
                move_cycles = 0
                
                while self.is_hunting and not battle_found:
                    # Check for target during movement (every few moves)
                    if move_cycles % 3 == 0:  # Check every 3 movements
                        if self.check_for_target():
                            self.window.after(0, self.target_found)
                            return
                    
                    # Check battle pixel
                    try:
                        current_color = pyautogui.pixel(*self.battle_pixel)
                        color_diff = sum(abs(a - b) for a, b in zip(current_color, self.battle_color))
                        if color_diff < 50:  # Tolerance for color variation
                            self.update_status(f"🎯 Battle detected! Color match: {current_color}")
                            # Immediately check text when battle pixel is detected
                            if self.check_for_target():
                                self.window.after(0, self.target_found)
                                return
                            battle_found = True
                            break
                    except Exception as e:
                        self.update_status(f"Pixel check error: {e}")
                    
                    # Random movement based on radio selection
                    if self.movement_mode.get() == "leftright":
                        # Move right (D)
                        press_duration = random.uniform(0.1, 1.3)
                        pyautogui.keyDown('d')
                        time.sleep(press_duration)
                        pyautogui.keyUp('d')
                        time.sleep(0.1)
                        # Move left (A)
                        press_duration = random.uniform(0.1, 1.3)
                        pyautogui.keyDown('a')
                        time.sleep(press_duration)
                        pyautogui.keyUp('a')
                    else:
                        # Move up (W)
                        press_duration = random.uniform(0.1, 1.3)
                        pyautogui.keyDown('w')
                        time.sleep(press_duration)
                        pyautogui.keyUp('w')
                        time.sleep(0.1)
                        # Move down (S)
                        press_duration = random.uniform(0.1, 1.3)
                        pyautogui.keyDown('s')
                        time.sleep(press_duration)
                        pyautogui.keyUp('s')
                    
                    move_cycles += 1
                    time.sleep(0.1)
                
                # Phase 2: Battle detected - wait and press 4 to exit
                if battle_found and self.is_hunting:
                    # Wait random time before exiting battle
                    wait_time = random.uniform(3.2, 4.2)
                    self.update_status(f"⏱ Waiting {wait_time:.1f}s before exiting battle...")
                    time.sleep(wait_time)
                    
                    # Final check before pressing 4
                    if self.check_for_target():
                        self.window.after(0, self.target_found)
                        return
                    
                    self.update_status("💫 Exiting battle (pressing 4)...")
                    pyautogui.keyDown('4')
                    time.sleep(random.uniform(0.2, 1.3))
                    pyautogui.keyUp('4')
                    
                    # Increment encounter counter
                    self.encounter_count += 1
                    self.window.after(0, self.update_encounter_display)
                    
                    # Phase 3: Wait for battle to end
                    self.update_status("⏳ Waiting for battle to end...")
                    wait_start = time.time()
                    while self.is_hunting and time.time() - wait_start < 10:  # Max 10 seconds wait
                        try:
                            current_color = pyautogui.pixel(*self.battle_pixel)
                            color_diff = sum(abs(a - b) for a, b in zip(current_color, self.battle_color))
                            if color_diff > 50:  # Color changed significantly
                                self.update_status("✅ Battle ended, resuming movement...")
                                break
                            time.sleep(0.5)
                        except:
                            time.sleep(0.5)
                            continue
                
                # Small pause before restarting
                time.sleep(random.uniform(0.5, 1.0))
                
        except Exception as e:
            self.update_status(f"❌ Error in hunt loop: {e}")
        finally:
            self.window.after(0, self.stop_hunting)
    
    def update_encounter_display(self):
        """Update encounter counter in GUI"""
        self.encounter_label.configure(text=f"Total Encounters: {self.encounter_count}")
    
    def target_found(self):
        """Handle target found"""
        self.stop_hunting()
        screenshot_path = None
        try:
            # Capture screenshot of text region
            screenshot = pyautogui.screenshot(region=self.text_region)
            screenshot_path = f"text_region_{int(time.time())}.png"
            screenshot.save(screenshot_path)
        except Exception as e:
            self.update_status(f"Screenshot error: {e}")
            screenshot_path = None
        # Send Discord notification with screenshot
        try:
            send_discord_notification(
                webhook_url=self.discord_webhook_url,
                pokemon_name=self.pokemon_to_hunt.get(),
                location=None,
                screenshot_path=screenshot_path
            )
            self.update_status("Discord notification sent!")
        except Exception as e:
            self.update_status(f"Discord notification error: {e}")
        messagebox.showinfo(
            "Target Found!", 
            f"✨ {self.pokemon_to_hunt.get().upper()} has been found! ✨\n\n"
            f"Total Encounters: {self.encounter_count}\n"
            f"Event: ✓, Shiny: ✓\n\n"
            "The hunt has been stopped."
        )
    
    def run(self):
        """Run the GUI"""
        self.window.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.window.mainloop()
    
    def on_closing(self):
        """Handle window closing"""
        if self.is_hunting:
            self.stop_hunting()
        self.window.destroy()

if __name__ == "__main__":
    app = PokemonHuntGUI()
    app.run()