import tkinter as tk
import memory

def install(root, anchor, send, log):
    bg, panel, cyan = '#070d16', '#101c2c', '#00dcff'
    bar = tk.Frame(root, bg=panel)
    bar.pack(fill='x', padx=25, pady=5, after=anchor)
    row = tk.Frame(bar, bg=panel)
    row.pack(fill='x', padx=8, pady=5)
    entry = tk.Entry(row, bg=bg, fg='white', insertbackground=cyan, font=('Segoe UI', 11))
    entry.pack(side='left', fill='x', expand=True, ipady=6)
    def submit(event=None):
        text = entry.get().strip()
        if text and send(text):
            entry.delete(0, 'end')
    def button(parent, label, fn):
        b = tk.Button(parent, text=label, command=fn, bg=bg, fg=cyan, relief='flat', padx=10, pady=5)
        b.pack(side='left', padx=3)
        return b
    button(row, 'SEND', submit)
    entry.bind('<Return>', submit)
    button(row, 'MIC PAUSE', lambda: send('__YAHURO_PAUSE__'))
    button(row, 'MIC RESUME', lambda: send('__YAHURO_RESUME__'))
    nav = tk.Frame(bar, bg=panel)
    nav.pack(fill='x', padx=8, pady=(0,5))
    def show(title, getter):
        win = tk.Toplevel(root)
        win.title('Yahuro | ' + title)
        win.geometry('540x400')
        win.configure(bg=bg)
        body = tk.Text(win, bg=panel, fg='white', wrap='word', padx=12, pady=12)
        body.pack(fill='both', expand=True, padx=12, pady=12)
        try:
            rows = getter()
            for item in rows:
                body.insert('end', ' | '.join(map(str,item)) if isinstance(item,(tuple,list)) else str(item))
                body.insert('end', '\n\n')
            if not rows: body.insert('end','No records yet.')
        except Exception as e:
            body.insert('end', 'Could not read records: ' + str(e))
        body.configure(state='disabled')
    button(nav, 'MEMORY', lambda: show('Memory', memory.recall))
    button(nav, 'NOTES', lambda: show('Notes', memory.get_notes))
    button(nav, 'TASKS', lambda: show('Tasks', memory.get_tasks))
    button(nav, 'HELP', lambda: send('what can you do'))
    button(nav, 'FULLSCREEN', lambda: root.attributes('-fullscreen', not root.attributes('-fullscreen')))
