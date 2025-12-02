from prometheus_fastapi_instrumentator import Instrumentator
instrumentator = Instrumentator()
def setup_metrics(app):
    instrumentator.instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)
