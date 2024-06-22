import logging
import sys
from src.controllers.gatewayconfig import GatewayConfig
# Configure logging

class Glogger:
    _glog=None
    level = logging.INFO
   
    @staticmethod
    def setlogger():
        # Get the root logger
        Glogger._glog = logging.getLogger("Glogger")

        # Configure the root logger
        Glogger.loglevel=GatewayConfig.get("loglevel","INFO")
        Glogger._glog.setLevel(Glogger.loglevel)
        formatter = logging.Formatter('%(asctime)s %(levelname)s: %(message)s')

        # Add a stream handler to the root logger
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        Glogger._glog.addHandler(console_handler)
        return Glogger._glog

    @staticmethod
    def log(message):
        if Glogger._glog is None:
            Glogger._glog = Glogger.setlogger()
        Glogger._glog.info(message)    
        # if Glogger.level == logging.DEBUG:
        #     Glogger._glog.debug(message)
        # elif Glogger.level == logging.INFO:
        #     Glogger._glog.info(message)
        # elif Glogger.level == logging.WARNING:
        #     Glogger._glog.warning(message)
        # elif Glogger.evel == logging.ERROR:
        #     Glogger._glog.error(message)
        # elif Glogger.level == logging.CRITICAL:
        #     Glogger._glog.critical(message)
            
        
        