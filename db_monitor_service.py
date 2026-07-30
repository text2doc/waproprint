"""Windows Service wrapper for the cross-platform monitor."""

import servicemanager
import win32event
import win32service
import win32serviceutil

from lib.MonitorService import MonitorService


class DBMonitorService(win32serviceutil.ServiceFramework):
    _svc_name_ = "DBMonitorService"
    _svc_display_name_ = "WaproPrint Database Monitor"
    _svc_description_ = "Monitors Wapro documents and submits print jobs."

    def __init__(self, args):
        super().__init__(args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self.monitor = MonitorService()

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        self.monitor.stop()
        win32event.SetEvent(self.stop_event)

    def SvcDoRun(self):
        servicemanager.LogInfoMsg("WaproPrint monitor started")
        self.main()

    def main(self):
        self.monitor.start()
