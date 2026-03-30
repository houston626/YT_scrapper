import customtkinter as ctk
import json
import threading
from youtube_comment_downloader import YoutubeCommentDownloader, SORT_BY_RECENT, SORT_BY_POPULAR
from tkinter import messagebox

# --- ОКНО ПРОМТОВ ---
class PromptWindow(ctk.CTkToplevel):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.title("Менеджер промтов для LLM")
        self.geometry("800x500")
        self.attributes('-topmost', True)

        # Можно потом вынести в файл
        self.prompts = self.load_prompts()

        self.selected_key = None

        # --- ЛЕВАЯ ПАНЕЛЬ ---
        self.left = ctk.CTkFrame(self, width=250)
        self.left.pack(side="left", fill="y", padx=5, pady=5)

        ctk.CTkLabel(self.left, text="Промты", font=("Arial", 14, "bold")).pack(pady=10)

        self.list_frame = ctk.CTkScrollableFrame(self.left)
        self.list_frame.pack(fill="both", expand=True, padx=5)

        self.btn_add = ctk.CTkButton(self.left, text="➕ Добавить", command=self.add_prompt)
        self.btn_add.pack(pady=5)

        self.btn_delete = ctk.CTkButton(self.left, text="❌ Удалить", fg_color="red", command=self.delete_prompt)
        self.btn_delete.pack(pady=5)

        # --- ПРАВАЯ ПАНЕЛЬ ---
        self.right = ctk.CTkFrame(self)
        self.right.pack(side="right", expand=True, fill="both", padx=5, pady=5)

        ctk.CTkLabel(self.right, text="Просмотр / Редактирование", font=("Arial", 14)).pack(pady=10)

        self.name_entry = ctk.CTkEntry(self.right, placeholder_text="Название промта")
        self.name_entry.pack(fill="x", padx=10, pady=5)

        self.text_box = ctk.CTkTextbox(self.right, height=250)
        self.text_box.pack(fill="both", expand=True, padx=10, pady=5)

        self.btn_save = ctk.CTkButton(self.right, text="💾 Сохранить изменения", command=self.save_prompt)
        self.btn_save.pack(pady=5)

        self.btn_copy = ctk.CTkButton(self.right, text="📋 Copy", command=self.copy_prompt)
        self.btn_copy.pack(pady=5)

        self.render_list()

    # -------------------------
    # UI
    # -------------------------
    def render_list(self):
        for widget in self.list_frame.winfo_children():
            widget.destroy()

        for name in self.prompts:
            btn = ctk.CTkButton(
                self.list_frame,
                text=name,
                anchor="w",
                command=lambda n=name: self.select_prompt(n)
            )
            btn.pack(fill="x", pady=2)

    def select_prompt(self, name):
        self.selected_key = name
        self.name_entry.delete(0, "end")
        self.name_entry.insert(0, name)

        self.text_box.delete("1.0", "end")
        self.text_box.insert("1.0", self.prompts[name])

    # -------------------------
    # CRUD
    # -------------------------
    def add_prompt(self):
        self.selected_key = None
        self.name_entry.delete(0, "end")
        self.text_box.delete("1.0", "end")

    def save_prompt(self):
        name = self.name_entry.get().strip()
        text = self.text_box.get("1.0", "end").strip()

        if not name or not text:
            messagebox.showerror("Ошибка", "Заполни имя и текст")
            return

        # если переименовали
        if self.selected_key and self.selected_key != name:
            self.prompts.pop(self.selected_key)

        self.prompts[name] = text
        self.selected_key = name

        self.save_to_file()
        self.render_list()

    def delete_prompt(self):
        if not self.selected_key:
            return

        if messagebox.askyesno("Подтверждение", "Удалить промт?"):
            self.prompts.pop(self.selected_key)
            self.selected_key = None

            self.name_entry.delete(0, "end")
            self.text_box.delete("1.0", "end")

            self.save_to_file()
            self.render_list()

    def copy_prompt(self):
        text = self.text_box.get("1.0", "end").strip()
        self.clipboard_clear()
        self.clipboard_append(text)
        messagebox.showinfo("Скопировано", "Промт скопирован!")

    # -------------------------
    # ФАЙЛ
    # -------------------------
    def load_prompts(self):
        try:
            with open("prompts.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {
                "Анализ тональности": "Проанализируй список комментариев...",
                "Поиск инсайтов": "Найди повторяющиеся жалобы...",
                "Тролли и боты": "Выяви подозрительные комментарии..."
            }

    def save_to_file(self):
        with open("prompts.json", "w", encoding="utf-8") as f:
            json.dump(self.prompts, f, ensure_ascii=False, indent=4)
# --- ГЛАВНОЕ ОКНО ---
class UltimateScraperApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("AI Data Hub v3.0")
        self.geometry("1000x750") 
        
        self.current_data = [] # Здесь храним результат до сохранения

        # Левая панель (Настройки)
        self.sidebar = ctk.CTkFrame(self, width=300, corner_radius=0)
        self.sidebar.pack(side="left", fill="y", padx=10, pady=10)

        ctk.CTkLabel(self.sidebar, text="Настройки сбора", font=("Arial", 18, "bold")).pack(pady=15)

        self.url_entry = ctk.CTkEntry(self.sidebar, placeholder_text="URL YouTube видео", width=250)
        self.url_entry.pack(pady=10)

        self.name_entry = ctk.CTkEntry(self.sidebar, placeholder_text="Имя файла (без .json)", width=250)
        self.name_entry.pack(pady=10)

        # Ползунок с отображением числа
        self.limit_val = ctk.IntVar(value=100)
        ctk.CTkLabel(self.sidebar, text="Лимит комментариев:").pack()
        self.limit_label_num = ctk.CTkLabel(self.sidebar, text="100", text_color="#1f538d", font=("Arial", 14, "bold"))
        self.limit_label_num.pack()
        self.limit_slider = ctk.CTkSlider(self.sidebar, from_=10, to=1000, 
                                         variable=self.limit_val, width=250,
                                         command=self.update_slider_label)
        self.limit_slider.pack(pady=5)

        # Переключатели
        self.switch_replies = ctk.CTkSwitch(self.sidebar, text="Скачивать ответы")
        self.switch_replies.select()
        self.switch_replies.pack(pady=10)

        self.sort_var = ctk.StringVar(value="Популярные")
        self.sort_menu = ctk.CTkOptionMenu(self.sidebar, values=["Популярные", "Новые"], variable=self.sort_var)
        self.sort_menu.pack(pady=10)

        self.btn_run = ctk.CTkButton(self.sidebar, text="ЗАПУСТИТЬ СБОР", fg_color="green", command=self.start_process)
        self.btn_run.pack(pady=20)

        self.btn_prompts = ctk.CTkButton(self.sidebar, text="ПРОМТЫ ДЛЯ LLM", fg_color="#555", command=self.open_prompts)
        self.btn_prompts.pack(pady=10)

        # Правая панель (Превью и Консоль)
        self.main_content = ctk.CTkFrame(self)
        self.main_content.pack(side="right", expand=True, fill="both", padx=10, pady=10)

        ctk.CTkLabel(self.main_content, text="Превью данных", font=("Arial", 16)).pack(pady=5)
        self.preview_box = ctk.CTkTextbox(self.main_content, width=600, height=350)
        self.preview_box.pack(pady=5, padx=10, fill="both", expand=True)

        self.btn_save = ctk.CTkButton(self.main_content, text="СОХРАНИТЬ В ФАЙЛ", state="disabled", command=self.save_to_json)
        self.btn_save.pack(pady=10)

        ctk.CTkLabel(self.main_content, text="Консоль событий", font=("Arial", 12)).pack()
        self.console = ctk.CTkTextbox(self.main_content, width=600, height=150, fg_color="#1a1a1a", text_color="lime")
        self.console.pack(pady=5, padx=10, fill="x")

    def update_slider_label(self, val):
        self.limit_label_num.configure(text=str(int(val)))

    def open_prompts(self):
        PromptWindow(self)

    def log(self, text):
        self.console.insert("end", f"> {text}\n")
        self.console.see("end")

    def start_process(self):
        threading.Thread(target=self.fetch_data, daemon=True).start()

    def fetch_data(self):
        url = self.url_entry.get()
        if not url: return messagebox.showerror("Ошибка", "Нет ссылки")
        
        self.btn_run.configure(state="disabled")
        self.preview_box.delete("1.0", "end")
        self.log("Загрузка данных...")

        try:
            dl = YoutubeCommentDownloader()
            sort = SORT_BY_POPULAR if self.sort_var.get() == "Популярные" else SORT_BY_RECENT
            gen = dl.get_comments_from_url(url, sort_by=sort)
            
            self.current_data = []
            count = 0
            limit = self.limit_val.get()
            get_replies = self.switch_replies.get()

            for c in gen:
                if count >= limit: break
                
                # Если это ответ, а мы их выключили — пропускаем
                if c.get('reply') and not get_replies:
                    continue

                item = {
                    "author": c['author'],
                    "text": c['text'],
                    "likes": c['votes'],
                    "time": c['time'],
                    "replies_count": c.get('replies', "0")
                }
                self.current_data.append(item)
                
                # Вывод в превью (кратко)
                self.preview_box.insert("end", f"[{item['author']}]: {item['text'][:80]}...\n\n")
                count += 1
                if count % 10 == 0: self.log(f"Загружено {count}...")

            self.log(f"Загрузка завершена. Собрано {count} шт.")
            self.btn_save.configure(state="normal")
            
        except Exception as e:
            self.log(f"ОШИБКА: {e}")
        finally:
            self.btn_run.configure(state="normal")

    def save_to_json(self):
        fname = self.name_entry.get() or "dataset"
        with open(f"{fname}.json", "w", encoding="utf-8") as f:
            json.dump(self.current_data, f, ensure_ascii=False, indent=4)
        messagebox.showinfo("ОК", f"Файл {fname}.json успешно сохранен!")

if __name__ == "__main__":
    app = UltimateScraperApp()
    app.mainloop()