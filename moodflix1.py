import customtkinter as ctk
import tkinter as tk  # Only used for StringVar and messagebox
from tkinter import messagebox
import requests
import json
import os
import webbrowser
from datetime import datetime
import threading
from PIL import Image
import io

# --- Constants & Configuration ---
TMDB_API_KEY = "f383edebd3bc06c4ec30e72eb89eab78"
HISTORY_FILE = "moodflix_history.json"
TMDB_IMAGE_BASE_URL = "https://image.tmdb.org/t/p/w500"
TMDB_PROFILE_BASE_URL = "https://image.tmdb.org/t/p/w185"

# --- Theme Configuration ---
ctk.set_appearance_mode("Dark")  # Modes: "System" (standard), "Dark", "Light"
ctk.set_default_color_theme("dark-blue")  # Themes: "blue" (standard), "green", "dark-blue"

# Colors for specific elements
COLOR_ACCENT = "#FFD700"      # Gold for highlights
COLOR_BG_CARD = "#2b2b2b"     # Card background
COLOR_TEXT_MAIN = "#FFFFFF"
COLOR_TEXT_SUB = "#AAAAAA"

# Mappings
genre_map = {
    "comedy": 35, "romance": 10749, "action": 28, "drama": 18,
    "sci-fi": 878, "thriller": 53, "animation": 16, "horror": 27,
    "crime": 80, "adventure": 12, "fantasy": 14, "family": 10751,
    "mystery": 9648, "western": 37, "history": 36, "music": 10402,
    "documentary": 99, "tv movie": 10770, "war": 10752
}

mood_to_genre = {
    "happy": "comedy", "sad": "drama", "bored": "action",
    "chill": "romance", "angry": "thriller", "nostalgic": "animation"
}

language_map = {
    "Any Industry": "",
    "Hollywood (English)": "en",
    "Bollywood (Hindi)": "hi",
    "Korean": "ko",
    "Japanese": "ja",
    "Tamil (Kollywood)": "ta",
    "Telugu (Tollywood)": "te"
}

# --- Backend API Logic ---
def fetch_movies(genre_id, language_code):
    """Fetches list of movies."""
    base_url = f"https://api.themoviedb.org/3/discover/movie?api_key={TMDB_API_KEY}&with_genres={genre_id}&sort_by=popularity.desc&language=en-US"
    url = f"{base_url}&with_original_language={language_code}" if language_code else base_url
    try:
        res = requests.get(url, timeout=5)
        res.raise_for_status()
        return res.json().get("results", [])
    except Exception as e:
        print(f"Error fetching movies: {e}")
        return []

def fetch_details(movie_id):
    """Fetches details and cast."""
    try:
        url_det = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key={TMDB_API_KEY}&language=en-US"
        url_cast = f"https://api.themoviedb.org/3/movie/{movie_id}/credits?api_key={TMDB_API_KEY}"
        url_watch = f"https://api.themoviedb.org/3/movie/{movie_id}/watch/providers?api_key={TMDB_API_KEY}"
        
        details = requests.get(url_det).json()
        cast = requests.get(url_cast).json().get("cast", [])[:8] # Top 8 cast
        providers = requests.get(url_watch).json().get("results", {}).get("IN", {})
        
        return details, cast, providers
    except Exception as e:
        print(f"Error fetching details: {e}")
        return None, [], {}

def get_ctk_image(path, base_url, size):
    """Downloads image and returns CTkImage."""
    if not path: return None
    try:
        response = requests.get(f"{base_url}{path}", stream=True, timeout=3)
        img_data = Image.open(io.BytesIO(response.content))
        return ctk.CTkImage(light_image=img_data, dark_image=img_data, size=size)
    except:
        return None

def save_to_history(entry):
    data = []
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r") as f: data = json.load(f)
        except: pass
    data.append(entry)
    with open(HISTORY_FILE, "w") as f: json.dump(data, f, indent=4)

def load_history():
    if not os.path.exists(HISTORY_FILE): return []
    try:
        with open(HISTORY_FILE, "r") as f: return list(reversed(json.load(f)))
    except: return []

# --- Custom Widgets ---

class MovieCard(ctk.CTkFrame):
    """A row representing a movie in the list."""
    def __init__(self, master, movie_data, on_click):
        super().__init__(master, fg_color=COLOR_BG_CARD, corner_radius=10)
        self.movie_data = movie_data
        self.on_click = on_click
        self.bind("<Button-1>", self._clicked)
        
        # Data
        title = movie_data.get('title', 'Unknown')
        year = movie_data.get('release_date', 'N/A')[:4]
        rating = movie_data.get('vote_average', 0.0)
        
        # Layout
        self.grid_columnconfigure(1, weight=1)
        
        # Icon/Poster placeholder
        self.icon_lbl = ctk.CTkLabel(self, text="🎬", font=("Segoe UI", 24))
        self.icon_lbl.grid(row=0, column=0, rowspan=2, padx=15, pady=10)
        self.icon_lbl.bind("<Button-1>", self._clicked)
        
        # Title
        self.title_lbl = ctk.CTkLabel(self, text=title, font=("Segoe UI", 16, "bold"), anchor="w", text_color=COLOR_TEXT_MAIN)
        self.title_lbl.grid(row=0, column=1, sticky="w", padx=(0, 10), pady=(10, 0))
        self.title_lbl.bind("<Button-1>", self._clicked)
        
        # Subtitle (Year | Rating)
        sub_text = f"{year}  |  ⭐ {rating:.1f}/10"
        self.sub_lbl = ctk.CTkLabel(self, text=sub_text, font=("Segoe UI", 12), text_color=COLOR_ACCENT, anchor="w")
        self.sub_lbl.grid(row=1, column=1, sticky="w", padx=(0, 10), pady=(0, 10))
        self.sub_lbl.bind("<Button-1>", self._clicked)

        # Arrow
        arrow = ctk.CTkLabel(self, text=">", font=("Arial", 16), text_color="gray")
        arrow.grid(row=0, column=2, rowspan=2, padx=15)
        arrow.bind("<Button-1>", self._clicked)

    def _clicked(self, event):
        self.on_click(self.movie_data)

# --- Main Application ---

class MoodFlixApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Window Setup
        self.title("MoodFlix 🎬")
        self.geometry("1000x700")
        self.resizable(True, True)
        
        # Data State
        self.selection = {"mood": None, "genre": None, "industry": None}
        self.current_movie = None
        self.movie_list = []
        
        # Navigation Stack
        self.frames = {}
        
        # -- Layout --
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True)
        
        # Initialize Pages
        self._init_header()
        self._init_pages()
        
        # Start
        self.show_frame("PageMood")

    def _init_header(self):
        header = ctk.CTkFrame(self.main_container, height=60, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 10))
        
        # Logo/Title
        title = ctk.CTkLabel(header, text="MoodFlix", font=("Impact", 28), text_color=COLOR_ACCENT)
        title.pack(side="left")
        
        subtitle = ctk.CTkLabel(header, text="  |  Cinematic Discovery", font=("Segoe UI", 14), text_color="gray")
        subtitle.pack(side="left", pady=(10, 0))
        
        # History Button
        hist_btn = ctk.CTkButton(header, text="History 🕒", width=100, height=32, 
                                 fg_color="transparent", border_width=1, border_color="gray",
                                 command=self.show_history_window)
        hist_btn.pack(side="right")
        
        # Home Button
        home_btn = ctk.CTkButton(header, text="🏠 Home", width=80, height=32,
                                 fg_color="transparent", text_color="white",
                                 command=lambda: self.show_frame("PageMood"))
        home_btn.pack(side="right", padx=10)

    def _init_pages(self):
        # We create container frames for each "Page"
        self.container = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.container.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        # 1. Mood Page
        self.frames["PageMood"] = self._create_mood_page(self.container)
        
        # 2. Genre Page
        self.frames["PageGenre"] = self._create_genre_page(self.container)
        
        # 3. Industry Page
        self.frames["PageIndustry"] = self._create_industry_page(self.container)
        
        # 4. List Page (Content is dynamic)
        self.frames["PageList"] = self._create_list_page(self.container)
        
        # 5. Details Page (Content is dynamic)
        self.frames["PageDetails"] = self._create_details_page(self.container)

    def show_frame(self, page_name):
        frame = self.frames[page_name]
        frame.tkraise()
        
        # Reset data if going home
        if page_name == "PageMood":
            self.selection = {"mood": None, "genre": None, "industry": None}

    # --- Page Builders ---

    def _create_mood_page(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=0, column=0, sticky="nsew")
        
        lbl = ctk.CTkLabel(frame, text="How are you feeling?", font=("Segoe UI", 32, "bold"))
        lbl.pack(pady=(40, 40))
        
        grid = ctk.CTkFrame(frame, fg_color="transparent")
        grid.pack()
        
        moods = [
            ("😄 Happy", "happy"), ("😢 Sad", "sad"), ("😴 Bored", "bored"),
            ("😌 Chill", "chill"), ("😠 Angry", "angry"), ("📷 Nostalgic", "nostalgic")
        ]
        
        for i, (txt, val) in enumerate(moods):
            btn = ctk.CTkButton(grid, text=txt, font=("Segoe UI", 18), width=200, height=60,
                                corner_radius=15, fg_color=COLOR_BG_CARD, hover_color=COLOR_ACCENT,
                                text_color=COLOR_TEXT_MAIN,
                                command=lambda v=val: self._on_mood_selected(v))
            btn.grid(row=i//3, column=i%3, padx=15, pady=15)
        return frame

    def _create_genre_page(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=0, column=0, sticky="nsew")
        
        ctk.CTkLabel(frame, text="Select a Genre", font=("Segoe UI", 28, "bold")).pack(pady=20)
        
        scroll = ctk.CTkScrollableFrame(frame, width=700, height=400, corner_radius=15)
        scroll.pack(fill="both", expand=True)
        
        # Add buttons to scroll frame
        genres = list(genre_map.keys())
        for i, g in enumerate(genres):
            btn = ctk.CTkButton(scroll, text=g.title(), font=("Segoe UI", 14), height=45,
                                fg_color=COLOR_BG_CARD,
                                command=lambda v=g: self._on_genre_selected(v))
            btn.grid(row=i//4, column=i%4, padx=10, pady=10, sticky="ew")
            
        for i in range(4): scroll.grid_columnconfigure(i, weight=1)
        return frame

    def _create_industry_page(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=0, column=0, sticky="nsew")
        
        ctk.CTkLabel(frame, text="Select Region", font=("Segoe UI", 28, "bold")).pack(pady=20)
        
        scroll = ctk.CTkScrollableFrame(frame, width=500, corner_radius=15)
        scroll.pack(fill="y", expand=True, pady=20)
        
        for name, code in language_map.items():
            btn = ctk.CTkButton(scroll, text=name, font=("Segoe UI", 16), height=50,
                                fg_color=COLOR_BG_CARD,
                                command=lambda v=name: self._on_industry_selected(v))
            btn.pack(fill="x", padx=20, pady=10)
        return frame

    def _create_list_page(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=0, column=0, sticky="nsew")
        
        # Top Bar
        top = ctk.CTkFrame(frame, fg_color="transparent")
        top.pack(fill="x", pady=(0,10))
        ctk.CTkLabel(top, text="Top Picks For You", font=("Segoe UI", 24, "bold")).pack(side="left")
        ctk.CTkButton(top, text="🔄 Shuffle", width=80, fg_color=COLOR_BG_CARD, 
                      command=self._fetch_movies).pack(side="right")
        
        # Results Scroll Area
        self.list_scroll = ctk.CTkScrollableFrame(frame, corner_radius=15)
        self.list_scroll.pack(fill="both", expand=True)
        
        self.loading_lbl = ctk.CTkLabel(self.list_scroll, text="Loading...", font=("Segoe UI", 16))
        
        return frame

    def _create_details_page(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=0, column=0, sticky="nsew")
        
        # Back Button
        ctk.CTkButton(frame, text="← Back to List", width=100, fg_color="transparent", 
                      border_width=1, text_color="gray",
                      command=lambda: self.show_frame("PageList")).pack(anchor="w", pady=(0,10))

        content = ctk.CTkFrame(frame, fg_color="transparent")
        content.pack(fill="both", expand=True)
        
        # Left: Poster
        self.poster_frame = ctk.CTkFrame(content, width=300, fg_color="transparent")
        self.poster_frame.pack(side="left", fill="y", padx=(0, 20))
        
        self.poster_lbl = ctk.CTkLabel(self.poster_frame, text="")
        self.poster_lbl.pack(pady=10)
        
        # Right: Info
        self.info_frame = ctk.CTkScrollableFrame(content, fg_color="transparent")
        self.info_frame.pack(side="left", fill="both", expand=True)
        
        # Widgets in Info Frame (placeholders)
        self.det_title = ctk.CTkLabel(self.info_frame, text="Title", font=("Segoe UI", 30, "bold"), anchor="w", wraplength=500)
        self.det_title.pack(fill="x")
        
        self.det_meta = ctk.CTkLabel(self.info_frame, text="2024 | Action | 2h 30m", font=("Segoe UI", 14), text_color=COLOR_ACCENT, anchor="w")
        self.det_meta.pack(fill="x", pady=(0, 15))
        
        self.det_desc = ctk.CTkTextbox(self.info_frame, height=150, fg_color=COLOR_BG_CARD, font=("Segoe UI", 14), wrap="word")
        self.det_desc.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(self.info_frame, text="Cast", font=("Segoe UI", 18, "bold"), anchor="w").pack(fill="x")
        self.cast_frame = ctk.CTkFrame(self.info_frame, fg_color="transparent") # Will hold cast chips
        self.cast_frame.pack(fill="x", pady=10)

        # Actions
        self.action_box = ctk.CTkFrame(self.info_frame, fg_color="transparent")
        self.action_box.pack(fill="x", pady=20)
        
        self.btn_watch = ctk.CTkButton(self.action_box, text="📺 Stream Now", fg_color=COLOR_ACCENT, text_color="black", hover_color="#D4AF37")
        self.btn_watch.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        self.btn_tmdb = ctk.CTkButton(self.action_box, text="Open TMDb", fg_color=COLOR_BG_CARD)
        self.btn_tmdb.pack(side="left", fill="x", expand=True)

        return frame

    # --- Logic Flow ---

    def _on_mood_selected(self, mood):
        self.selection["mood"] = mood
        self.show_frame("PageGenre")

    def _on_genre_selected(self, genre):
        self.selection["genre"] = genre
        self.show_frame("PageIndustry")

    def _on_industry_selected(self, industry_name):
        self.selection["industry"] = industry_name
        self.show_frame("PageList")
        self._fetch_movies()

    def _fetch_movies(self):
        # Clear list
        for widget in self.list_scroll.winfo_children():
            widget.destroy()
        
        self.loading_lbl = ctk.CTkLabel(self.list_scroll, text="Fetching Movies...", font=("Segoe UI", 18))
        self.loading_lbl.pack(pady=50)
        self.update() # Force redraw

        # Threading for API
        threading.Thread(target=self._thread_fetch_movies, daemon=True).start()

    def _thread_fetch_movies(self):
        genre_key = self.selection["genre"]
        industry_key = self.selection["industry"]
        
        # Fallback if genre missing
        if not genre_key: genre_key = mood_to_genre[self.selection["mood"]]
            
        g_id = genre_map.get(genre_key, 35)
        l_code = language_map.get(industry_key, "")
        
        results = fetch_movies(g_id, l_code)
        
        # Back to UI thread
        self.after(0, lambda: self._populate_list(results))

    def _populate_list(self, movies):
        self.loading_lbl.destroy()
        self.movie_list = movies
        
        if not movies:
            ctk.CTkLabel(self.list_scroll, text="No movies found :(", font=("Segoe UI", 18)).pack(pady=50)
            return

        for m in movies:
            card = MovieCard(self.list_scroll, m, self._on_movie_clicked)
            card.pack(fill="x", pady=5, padx=5)

    def _on_movie_clicked(self, movie_data):
        self.current_movie = movie_data
        self.show_frame("PageDetails")
        self._load_details(movie_data)

    def _load_details(self, movie_data):
        # Reset UI
        self.det_title.configure(text=movie_data['title'])
        self.det_desc.delete("1.0", "end")
        self.det_desc.insert("1.0", "Loading details...")
        self.poster_lbl.configure(image=None, text="Loading...")
        for w in self.cast_frame.winfo_children(): w.destroy()
        
        threading.Thread(target=self._thread_load_details, args=(movie_data['id'],), daemon=True).start()

    def _thread_load_details(self, m_id):
        details, cast, providers = fetch_details(m_id)
        
        # Load Poster
        poster_path = details.get('poster_path')
        poster_img = get_ctk_image(poster_path, TMDB_IMAGE_BASE_URL, (300, 450)) if poster_path else None
        
        self.after(0, lambda: self._update_details_ui(details, cast, providers, poster_img))

    def _update_details_ui(self, details, cast, providers, poster_img):
        # Text Info
        self.det_meta.configure(text=f"{details.get('release_date', 'N/A')}  |  {details.get('runtime')} min  |  ⭐ {details.get('vote_average'):.1f}")
        
        self.det_desc.delete("1.0", "end")
        self.det_desc.insert("1.0", details.get('overview', 'No overview available.'))
        
        # Poster
        if poster_img:
            self.poster_lbl.configure(image=poster_img, text="")
        else:
            self.poster_lbl.configure(text="No Image")
        
        # Cast Chips
        for actor in cast:
            chip = ctk.CTkLabel(self.cast_frame, text=f"👤 {actor['name']}", 
                                fg_color=COLOR_BG_CARD, corner_radius=10, padx=10, pady=5)
            chip.pack(side="left", padx=5)
            
        # Buttons logic
        link = providers.get('link')
        if link:
            self.btn_watch.configure(state="normal", command=lambda: webbrowser.open(link))
            self.btn_watch.configure(text="📺 Stream Now")
        else:
            self.btn_watch.configure(state="disabled", text="Not Available to Stream")
            
        self.btn_tmdb.configure(command=lambda: webbrowser.open(f"https://www.themoviedb.org/movie/{details['id']}"))

        # Save History
        entry = {
            "title": details['title'],
            "mood": self.selection['mood'],
            "genre": self.selection['genre'],
            "industry": self.selection['industry'],
            "time": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        save_to_history(entry)

    def show_history_window(self):
        win = ctk.CTkToplevel(self)
        win.title("Watch History")
        win.geometry("500x400")
        
        scroll = ctk.CTkScrollableFrame(win)
        scroll.pack(fill="both", expand=True, padx=10, pady=10)
        
        history = load_history()
        if not history:
            ctk.CTkLabel(scroll, text="No history yet.").pack(pady=20)
        
        for h in history:
            txt = f"🎬 {h['title']}\nMood: {h['mood']} | {h['time']}"
            lbl = ctk.CTkLabel(scroll, text=txt, fg_color=COLOR_BG_CARD, corner_radius=8, anchor="w", justify="left", padx=10, pady=10)
            lbl.pack(fill="x", pady=5)

if __name__ == "__main__":
    app = MoodFlixApp()
    app.mainloop()