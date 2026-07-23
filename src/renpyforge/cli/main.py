import argparse
from pathlib import Path
import sys

from colorama import init, Fore, Style

from renpyforge.cli.reporters import ConsoleReporter, JsonReporter
from renpyforge.adapters import AdapterFactory

def main():
    init(autoreset=True)
    
    parser = argparse.ArgumentParser(description="Forge - Make your game smaller. Without breaking it.")
    subparsers = parser.add_subparsers(dest="command")
    
    gui_parser = subparsers.add_parser("gui", help="Launch the Forge GUI")
    gui_parser.add_argument("path", nargs="?", type=str, help="Optional path to load immediately")
    
    analyze_parser = subparsers.add_parser("analyze", help="Analyze a Ren'Py project")
    analyze_parser.add_argument("path", type=str, help="Path to the Ren'Py project or any subdirectory inside it")
    analyze_parser.add_argument("--format", type=str, choices=["console", "json", "gui"], default="console", help="Output format")
    
    stage_parser = subparsers.add_parser("stage", help="Safely stage a Ren'Py project for optimization")
    stage_parser.add_argument("path", type=str, help="Path to the Ren'Py project")
    stage_parser.add_argument("--output", type=str, help="Optional output workspace directory")
    
    args = sys.argv[1:]
    
    # If the first argument is an existing path or just not one of the commands, we assume it's a path for the GUI
    if args and args[0] not in ["gui", "analyze", "stage"] and not args[0].startswith("-"):
        # Implicit GUI command
        path_arg = args[0]
        sys.argv.insert(1, "gui")
        
    args = parser.parse_args()
    
    if args.command == "gui" or args.command is None:
        launch_gui(args.path if hasattr(args, 'path') else None)
    elif args.command == "analyze":
        analyze_project(args.path, args.format)
    elif args.command == "stage":
        stage_project(args.path, args.output)

def launch_gui(path_str: str = None):
    import sys
    from PySide6.QtWidgets import QApplication
    from PySide6.QtNetwork import QLocalSocket, QLocalServer
    from renpyforge.gui.main_window import MainWindow
    
    server_name = "forge_single_instance_server"
    
    # Check if instance already exists
    socket = QLocalSocket()
    socket.connectToServer(server_name)
    if socket.waitForConnected(500):
        # Already running. Send path if we have one.
        if path_str:
            socket.write(path_str.encode('utf-8'))
            socket.waitForBytesWritten(1000)
        print("Forge is already running. Opening project in existing window.")
        sys.exit(0)
        
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
        
    # Start the server
    server = QLocalServer()
    # Remove existing socket file if it crashed previously
    QLocalServer.removeServer(server_name)
    server.listen(server_name)
    
    window = MainWindow(initial_path=path_str)
    
    def handle_new_connection():
        client = server.nextPendingConnection()
        if client.waitForReadyRead(1000):
            data = client.readAll().data().decode('utf-8')
            if data:
                window.load_new_project_path(data)
                
    server.newConnection.connect(handle_new_connection)
    
    window.show()
    sys.exit(app.exec())

def analyze_project(path_str: str, output_format: str):
    path = Path(path_str)
    
    if output_format == "console":
        print(f"Scanning {path_str}...")
    
    adapter, project = AdapterFactory.get_adapter_for(path)
    
    if not project:
        print(f"{Fore.RED}Error: No project detected at or above '{path}'{Style.RESET_ALL}")
        sys.exit(1)
        
    print(f"Project detected:\n{Style.BRIGHT}{project.root_path.name}{Style.RESET_ALL} ({project.type.value})\n")
    print(f"Confidence:\n{project.confidence}%\n")
    
    print("Analyzing project...")
    result = adapter.analyze(project)
    
    if output_format == "json":
        reporter = JsonReporter()
    else:
        reporter = ConsoleReporter()
        
    reporter.report(result)

def stage_project(path_str: str, output_str: str):
    import sys
    import uuid
    from colorama import Fore, Style
    from renpyforge.staging.manager import StagingManager
    from renpyforge.models.staging import StagingConfig
    
    path = Path(path_str)
    
    print(f"{Style.BRIGHT}{Fore.CYAN}Forge - Safe Staging{Style.RESET_ALL}")
    print(f"{Fore.CYAN}────────────────────────────{Style.RESET_ALL}\n")
    
    adapter, project = AdapterFactory.get_adapter_for(path)
    
    if not project:
        print(f"{Fore.RED}Error: No project detected at or above '{path}'{Style.RESET_ALL}")
        sys.exit(1)
        
    print("1. Analyzing original project...")
    original_analysis = adapter.analyze(project)
    
    if output_str:
        workspace = Path(output_str)
    else:
        workspace = Path.home() / ".cache" / "renpyforge" / "staging" / f"{project.root_path.name}-{str(uuid.uuid4())[:8]}"
        
    config = StagingConfig(
        source_path=project.root_path,
        workspace_path=workspace
    )
    
    print(f"2. Creating staging workspace at: {workspace}")
    manager = StagingManager()
    result = manager.create_staging(config, original_analysis)
    
    if result.is_valid:
        print(f"\n{Style.BRIGHT}{Fore.GREEN}✓ Staging Successful!{Style.RESET_ALL}")
        print("Your original project is protected.")
        print(f"Workspace: {result.config.workspace_path}")
        print(f"Manifest: {result.manifest_path}")
    else:
        print(f"\n{Style.BRIGHT}{Fore.RED}❌ Staging Failed!{Style.RESET_ALL}")
        print(result.error_message)
        if result.integrity_report:
            print("\nIntegrity Details:")
            print(result.integrity_report)
        sys.exit(1)

if __name__ == "__main__":
    main()
