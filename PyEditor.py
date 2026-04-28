import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess
import os
from pygments import lex
from pygments.lexers import PythonLexer
from pygments.token import Token

# ====================== MAIN WINDOW ======================
root = tk.Tk()
root.title("PyEditor")
root.geometry("1280x760")
root.configure(bg="#1e1e2e")

# ====================== LAYOUT ======================
main_frame = tk.Frame(root, bg="#1e1e2e")
main_frame.pack(fill="both", expand=True)

# Editor + Console area (no sidebar)
right_frame = tk.Frame(main_frame, bg="#1e1e2e")
right_frame.pack(fill="both", expand=True)

# Tabs
notebook = ttk.Notebook(right_frame)
notebook.pack(fill="both", expand=True, padx=6, pady=(6, 0))

# Console (hidden by default)
console_frame = tk.Frame(right_frame, bg="#11111b")
console_label = tk.Label(console_frame, text=" CONSOLE ", bg="#181825", fg="#89b4fa",
                         font=("Segoe UI", 9, "bold"))

console = tk.Text(console_frame, bg="#11111b", fg="#a6e3a1", font=("Consolas", 11),
                  height=12, relief="flat")

# ====================== GLOBAL VARIABLES ======================
tabs = {}                    # frame → {"text": Text widget, "file": path}
current_theme = "dark"       # "dark" or "light"
console_visible = False

# ====================== THEME COLORS ======================
def get_theme_colors():
    if current_theme == "dark":
        return {
            "root_bg": "#1e1e2e",
            "editor_bg": "#1e1e2e",
            "editor_fg": "#cdd6f4",
            "insert": "#89b4fa",
            "console_bg": "#11111b",
            "console_fg": "#a6e3a1",
            "console_label_bg": "#181825",
            "console_label_fg": "#89b4fa"
        }
    else:
        return {
            "root_bg": "#f8f9fa",
            "editor_bg": "#ffffff",
            "editor_fg": "#212529",
            "insert": "#212529",
            "console_bg": "#f1f3f5",
            "console_fg": "#212529",
            "console_label_bg": "#e9ecef",
            "console_label_fg": "#0d6efd"
        }

# ====================== APPLY THEME ======================
def apply_theme():
    colors = get_theme_colors()
    
    root.configure(bg=colors["root_bg"])
    main_frame.configure(bg=colors["root_bg"])
    right_frame.configure(bg=colors["root_bg"])
    console_frame.configure(bg=colors["console_bg"])
    console_label.configure(bg=colors["console_label_bg"], fg=colors["console_label_fg"])
    console.configure(bg=colors["console_bg"], fg=colors["console_fg"])
    
    # Update all open editors
    for data in tabs.values():
        data["text"].config(
            bg=colors["editor_bg"],
            fg=colors["editor_fg"],
            insertbackground=colors["insert"]
        )

# ====================== TOGGLE THEME ======================
def toggle_theme():
    global current_theme
    current_theme = "light" if current_theme == "dark" else "dark"
    apply_theme()

# ====================== EDITOR TABS ======================
def create_new_tab(content="", filepath=None):
    frame = tk.Frame(notebook, bg="#1e1e2e")
    
    editor = tk.Text(frame, font=("Consolas", 13), undo=True, relief="flat",
                     padx=12, pady=12, wrap="none")
    editor.pack(fill="both", expand=True)
    
    if content:
        editor.insert("1.0", content)
    
    tab_title = os.path.basename(filepath) if filepath else "Untitled.py"
    notebook.add(frame, text=tab_title)
    notebook.select(frame)
    
    tabs[frame] = {"text": editor, "file": filepath}
    
    # Apply current theme to new editor
    colors = get_theme_colors()
    editor.config(bg=colors["editor_bg"], fg=colors["editor_fg"], insertbackground=colors["insert"])
    
    editor.focus_set()
    editor.bind("<KeyRelease>", lambda e: highlight_syntax(editor))

# Simple syntax highlighting
def highlight_syntax(text_widget):
    text_widget.tag_remove("keyword", "1.0", "end")
    code = text_widget.get("1.0", "end")
    
    for token, content in lex(code, PythonLexer()):
        if token in Token.Keyword:
            start = "1.0"
            while True:
                pos = text_widget.search(content, start, "end", exact=True)
                if not pos:
                    break
                end = f"{pos}+{len(content)}c"
                text_widget.tag_add("keyword", pos, end)
                start = end + "+1c"
    
    text_widget.tag_config("keyword", foreground="#f5c2e7")

# ====================== RUN CODE (Compiler) ======================
def run_code():
    global console_visible
    
    # Show console area only when Run is clicked (first time or if hidden)
    if not console_visible:
        console_label.pack(anchor="w", padx=10, pady=(8, 4))
        console.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        console_frame.pack(fill="x", padx=6, pady=6)
        console_visible = True
    
    console.delete("1.0", tk.END)
    console.insert(tk.END, "▶ Running Python code...\n\n")
    
    try:
        current_tab = notebook.nametowidget(notebook.select())
        data = tabs[current_tab]
        
        # Save before running
        if not data["file"]:
            save_path = filedialog.asksaveasfilename(
                defaultextension=".py",
                filetypes=[("Python Files", "*.py")]
            )
            if not save_path:
                return
            data["file"] = save_path
        
        with open(data["file"], "w", encoding="utf-8") as f:
            f.write(data["text"].get("1.0", tk.END))
        
        # Execute
        result = subprocess.run(
            ["python", data["file"]],
            capture_output=True,
            text=True,
            timeout=15
        )
        
        if result.stdout:
            console.insert(tk.END, result.stdout)
        if result.stderr:
            console.insert(tk.END, result.stderr, "error")
        
        console.see(tk.END)
        
    except subprocess.TimeoutExpired:
        console.insert(tk.END, "Error: Code execution timed out!", "error")
    except Exception as e:
        console.insert(tk.END, f"Error: {str(e)}\n", "error")

console.tag_config("error", foreground="#f38ba8")

# ====================== FILE OPERATIONS ======================
def open_file():
    filepath = filedialog.askopenfilename(
        filetypes=[("Python Files", "*.py"), ("Text Files", "*.txt"), ("All Files", "*.*")]
    )
    if filepath:
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                create_new_tab(f.read(), filepath)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open file:\n{str(e)}")

def save_current_file():
    try:
        current_tab = notebook.nametowidget(notebook.select())
        data = tabs[current_tab]
        
        if data["file"]:
            with open(data["file"], "w", encoding="utf-8") as f:
                f.write(data["text"].get("1.0", tk.END))
            messagebox.showinfo("Saved", "File saved successfully!")
        else:
            save_as()
    except:
        messagebox.showerror("Error", "Failed to save file.")

def save_as():
    current_tab = notebook.nametowidget(notebook.select())
    data = tabs[current_tab]
    filepath = filedialog.asksaveasfilename(defaultextension=".py")
    if filepath:
        data["file"] = filepath
        save_current_file()

# ====================== MENU BAR ======================
menubar = tk.Menu(root)
root.config(menu=menubar)

file_menu = tk.Menu(menubar, tearoff=0)
menubar.add_cascade(label="File", menu=file_menu)
file_menu.add_command(label="New File", command=lambda: create_new_tab())
file_menu.add_command(label="Open File", command=open_file)
file_menu.add_separator()
file_menu.add_command(label="Save", command=save_current_file, accelerator="Ctrl+S")
file_menu.add_command(label="Save As...", command=save_as)

run_menu = tk.Menu(menubar, tearoff=0)
menubar.add_cascade(label="Run", menu=run_menu)
run_menu.add_command(label="Run Code ▶", command=run_code, accelerator="F5")

view_menu = tk.Menu(menubar, tearoff=0)
menubar.add_cascade(label="View", menu=view_menu)
view_menu.add_command(label="Toggle Dark / Light Theme", command=toggle_theme)

# ====================== SHORTCUTS ======================
root.bind("<Control-s>", lambda e: save_current_file())
root.bind("<F5>", lambda e: run_code())

# ====================== START APP ======================
# Start with one empty tab (no welcome text)
create_new_tab()

# Initial theme apply
apply_theme()

root.mainloop()