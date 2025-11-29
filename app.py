from textual.app import App
from screens import MainMenu, ConfigScreen

class MuxStationApp(App):
    CSS = """
    Screen { 
        align: center middle; 
    }
    
    /* The ASCII Art Banner Styling */
    #ascii_art {
        color: magenta;
        text-style: bold;
        content-align: center middle;
        height: auto;
        margin-bottom: 1;
        /* Ensure it doesn't wrap unexpectedly */
        width: 100%;
    }
    
    /* Main Menu Layout - INCREASED WIDTH TO 80 */
    #menu_container { 
        width: 80; 
        height: auto; 
        padding: 1;
    }

    #info_panel {
        border: solid blue;
        background: $surface-lighten-1;
        padding: 1 2;
        margin-bottom: 1;
        height: auto;
    }

    .info_text { width: 100%; }
    .section_title { margin-bottom: 1; color: cyan; }
    .preview_text { margin-top: 1; width: 100%; content-align: center middle; }
    .spacer { height: 1; }

    #button_panel { height: auto; }
    Button { width: 100%; margin: 0 0 1 0; }
    
    /* Config Screen */
    ConfigScreen Container { 
        width: 80; 
        height: auto; 
        border: heavy blue; 
        padding: 1 2; 
    }
    ConfigScreen Label { margin-top: 1; color: cyan; }
    
    .buttons { align: center middle; margin-top: 2; height: auto; }
    .buttons Button { width: 20; margin: 0 1; }

    /* Progress Screen */
    #progress_container { 
        width: 80%; 
        height: 80%; 
        border: heavy green; 
    }
    
    RichLog { 
        background: $surface; 
        border: solid gray; 
        height: 1fr; 
        margin: 1 0; 
    }
    
    #status_label { text-style: bold; color: yellow; margin-bottom: 1; }
    
    ProgressBar { width: 100%; margin-bottom: 1; }
    
    /* Action Buttons in Progress Screen */
    .action_buttons { align: center middle; height: auto; margin-top: 1; }
    .action_buttons Button { width: 20; margin: 0 1; }
    """

    def on_mount(self) -> None:
        self.install_screen(MainMenu(), name="main")
        self.install_screen(ConfigScreen(), name="config")
        self.push_screen("main")

if __name__ == "__main__":
    app = MuxStationApp()
    app.run()