"""Windows service wrapper (pywin32), Windows only.

Installation, from an administrator PowerShell, with a full Python rather than a venv, where pythonservice.exe cannot find the Python DLL:
    python.exe -m sensedoc.winservice --config C:\\chemin\\config.toml --startup auto install
then start, stop, remove with the same command, or from services.msc.
"""

from pathlib import Path
import sys
import threading

import servicemanager
import win32service
import win32serviceutil

# Absolute import: pythonservice.exe loads this module by its dotted name, outside any package context.
from sensedoc.service import serve


NAME = "SenseDocAI"
# Seconds left to a Gemini call in flight after a stop request before the process ends; nothing is published meanwhile.
STOP_GRACE = 10


class SenseDocService(win32serviceutil.ServiceFramework):
    _svc_name_ = NAME
    _svc_display_name_ = "SenseDoc AI"
    _svc_description_ = "Nomme et rend recherchables les PDF déposés dans le répertoire d’entrée."

    def __init__(self, args):
        super().__init__(args)
        self.stop = threading.Event()

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING, waitHint=(STOP_GRACE + 5) * 1000)
        self.stop.set()

    def SvcDoRun(self):
        config = win32serviceutil.GetServiceCustomOption(NAME, "config")
        worker = threading.Thread(target=self.work, args=(config,), daemon=True)
        worker.start()
        # Returns when Windows asks to stop or when the service ends by itself (configuration refused).
        while worker.is_alive() and not self.stop.wait(1):
            pass
        worker.join(STOP_GRACE)

    def work(self, config):
        try:
            if not config:
                raise ValueError("aucun fichier de configuration : réinstaller avec --config")
            serve(Path(config), self.stop)
        except Exception as error:
            servicemanager.LogErrorMsg(f"SenseDoc AI : refus de démarrer ou arrêt sur erreur : {error}")


def main(argv: list[str] | None = None) -> None:
    argv = list(sys.argv if argv is None else argv)
    config = None
    if "--config" in argv:
        index = argv.index("--config")
        config = str(Path(argv[index + 1]).resolve())
        del argv[index:index + 2]
    if config is None and {"install", "update"} & set(argv):
        sys.exit("sensedoc : --config <fichier TOML> est requis pour install et update")

    def remember(options):
        if config:
            win32serviceutil.SetServiceCustomOption(NAME, "config", config)

    win32serviceutil.HandleCommandLine(
        SenseDocService, serviceClassString="sensedoc.winservice.SenseDocService", argv=argv, customOptionHandler=remember,
    )


if __name__ == "__main__":
    main()
