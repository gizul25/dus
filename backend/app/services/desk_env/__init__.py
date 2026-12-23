import logging 



logger = logging.getLogger(__name__)

class DeskEnvironmentIntegrationReal(DeskEnvironmentIntegration):
    def __init__(self, app: FastAPI):
        self.app = app