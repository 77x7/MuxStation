import os
from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Header, Footer, Button, Static, Input, RichLog, ProgressBar, Label
from textual.containers import Container, Horizontal
from textual import work, events
import logic
import config
import utils

class ProgressScreen(Screen):
    """Screen that runs the background jobs and shows logs."""
    def __init__(self, mode="extract"):
        super().__init__()
        self.mode = mode
        self.conf = config.load_config()
        self.is_stopping = False  # Flag to control stopping

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Container(
            Label("Initializing...", id="status_label"),
            ProgressBar(total=100, show_eta=True, id="pbar"),
            RichLog(highlight=True, markup=True, id="log"),
            
            # Action Buttons
            Horizontal(
                Button("Stop", id="stop", variant="error"),
                Button("Back", id="back", disabled=True),
                classes="action_buttons"
            ),
            id="progress_container"
        )

    def on_mount(self) -> None:
        self.run_job()

    def _enable_back_button(self):
        # Disable Stop, Enable Back
        self.query_one("#stop").disabled = True
        btn = self.query_one("#back")
        btn.disabled = False
        btn.focus()

    @work(exclusive=True, thread=True)
    def run_job(self) -> None:
        worker_func = logic.process_extraction if self.mode == "extract" else logic.process_merge
        
        log = self.query_one(RichLog)
        pbar = self.query_one(ProgressBar)
        lbl = self.query_one("#status_label")

        try:
            # We pass a lambda function so logic.py can check self.is_stopping dynamically
            for msg_type, payload in worker_func(self.conf, lambda: self.is_stopping):
                if msg_type == "error":
                    self.app.call_from_thread(log.write, f"[bold red]Error:[/] {payload}")
                    break
                elif msg_type == "start":
                    self.app.call_from_thread(pbar.update, total=payload)
                elif msg_type == "progress":
                    self.app.call_from_thread(lbl.update, payload)
                elif msg_type == "log":
                    self.app.call_from_thread(log.write, payload)
                elif msg_type == "step":
                    self.app.call_from_thread(pbar.advance, payload)
        except Exception as e:
             self.app.call_from_thread(log.write, f"[bold red]Critical Error:[/] {e}")

        final_msg = "Process Stopped." if self.is_stopping else "Job Complete!"
        self.app.call_from_thread(lbl.update, final_msg)
        self.app.call_from_thread(self._enable_back_button)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "back":
            self.app.pop_screen()
        elif event.button.id == "stop":
            self.is_stopping = True
            self.query_one("#stop").disabled = True
            self.query_one(RichLog).write("[bold yellow]Stopping... please wait for current file to finish.[/]")

class ConfigScreen(Screen):
    """Screen for editing settings."""
    def compose(self) -> ComposeResult:
        yield Header()
        self.conf = config.load_config()
        
        yield Container(
            Label("Input Directory:"),
            Input(value=self.conf['INPUT_DIR'], id="input_dir"),
            Label("Subtitles Directory:"),
            Input(value=self.conf['SUBS_DIR'], id="subs_dir"),
            Label("Output Directory:"),
            Input(value=self.conf['OUTPUT_DIR'], id="output_dir"),
            Label("Naming Scheme ({ep}, {original}):"),
            Input(value=self.conf['NAMING_SCHEME'], id="naming"),
            
            Label("Extra Font Folders (Comma separated):"),
            Input(value=",".join(self.conf['EXTRA_FONT_DIRS']), id="extras"),
            
            Horizontal(
                Button("Save", variant="success", id="save"),
                Button("Cancel", variant="error", id="cancel"),
                classes="buttons"
            )
        )

    def on_key(self, event: events.Key) -> None:
        if event.key == "down": self.focus_next()
        elif event.key == "up": self.focus_previous()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.app.pop_screen()
        elif event.button.id == "save":
            self.conf['INPUT_DIR'] = self.query_one("#input_dir").value
            self.conf['SUBS_DIR'] = self.query_one("#subs_dir").value
            self.conf['OUTPUT_DIR'] = self.query_one("#output_dir").value
            self.conf['NAMING_SCHEME'] = self.query_one("#naming").value
            extras = self.query_one("#extras").value
            self.conf['EXTRA_FONT_DIRS'] = [x.strip() for x in extras.split(",") if x.strip()]
            config.save_config(self.conf)
            self.app.pop_screen()

class MainMenu(Screen):
    """The Home Screen."""
    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Container(
            Static("ANIME MUXING STATION v0.4", id="title"),
            Container(
                Label("[u b]Current Settings[/]", classes="section_title"),
                Static("", id="lbl_input", classes="info_text"),
                Static("", id="lbl_subs", classes="info_text"),
                Static("", id="lbl_output", classes="info_text"),
                Static("", classes="spacer"),
                Label("[u b]Naming Preview[/]", classes="section_title"),
                Static("", id="lbl_preview", classes="preview_text"),
                id="info_panel"
            ),
            Container(
                Button("Configuration", id="btn_config", variant="primary"),
                Button("Extract Assets", id="btn_extract", variant="warning"),
                Button("Optimize & Merge", id="btn_merge", variant="success"),
                Button("Exit", id="btn_exit", variant="error"),
                id="button_panel"
            ),
            id="main_container"
        )
        yield Footer()

    def on_mount(self) -> None:
        self.refresh_config_display()
        self.set_timer(0.1, lambda: self.query_one("#btn_config").focus())

    def on_screen_resume(self) -> None:
        self.refresh_config_display()
        self.set_timer(0.1, lambda: self.query_one("#btn_config").focus())

    def on_resize(self, event: events.Resize) -> None:
        self.refresh_config_display()

    def on_key(self, event: events.Key) -> None:
        if event.key == "down": self.focus_next()
        elif event.key == "up": self.focus_previous()

    def refresh_config_display(self):
        conf = config.load_config()
        container_width = self.query_one("#info_panel").size.width
        max_len = max(20, container_width - 15)

        def fmt(path, color): 
            if not path: return "[red]Not Set[/]"
            if len(path) > max_len: return f"[{color}]...{path[-(max_len-3):]}[/]"
            return f"[{color}]{path}[/]"

        inp_c = "green" if conf['INPUT_DIR'] else "red"
        sub_c = "green" if conf['SUBS_DIR'] else "red"
        out_c = "green" if conf['OUTPUT_DIR'] else "red"

        self.query_one("#lbl_input").update(f"[b]Input:[/b]  {fmt(conf['INPUT_DIR'], inp_c)}")
        self.query_one("#lbl_subs").update(f"[b]Subs:[/b]   {fmt(conf['SUBS_DIR'], sub_c)}")
        self.query_one("#lbl_output").update(f"[b]Output:[/b] {fmt(conf['OUTPUT_DIR'], out_c)}")

        scheme = conf.get("NAMING_SCHEME", "{original}")
        if not scheme: scheme = "{original}"
        filename = "ShowName.S01E01.mkv"
        ep_num = 1
        
        if conf['INPUT_DIR'] and os.path.exists(conf['INPUT_DIR']):
            try:
                files = sorted([f for f in os.listdir(conf['INPUT_DIR']) if f.endswith(".mkv")])
                if files:
                    filename = files[0]
                    found = utils.extract_episode_number(filename)
                    if found is not None: ep_num = found
            except: pass

        result = scheme.replace("{ep}", f"{ep_num:02d}").replace("{original}", filename)
        if not result.endswith(".mkv"): result += ".mkv"
        self.query_one("#lbl_preview").update(f"[black on green] {result} [/]")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn_exit": self.app.exit()
        elif event.button.id == "btn_config": self.app.push_screen("config")
        elif event.button.id == "btn_extract": self.app.push_screen(ProgressScreen(mode="extract"))
        elif event.button.id == "btn_merge": self.app.push_screen(ProgressScreen(mode="merge"))