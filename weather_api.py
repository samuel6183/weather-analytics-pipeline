import ssl
import sys

import requests


FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
HOURLY_VARIABLES = ("temperature_2m", "relative_humidity_2m", "wind_speed_10m")


def get_forecast(params):
    """Fetch Open-Meteo weather using the Windows trust store on Windows."""
    if sys.platform != "win32":
        return requests.get(FORECAST_URL, params=params, timeout=30)

    import truststore

    ssl_context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)

    class WindowsTrustAdapter(requests.adapters.HTTPAdapter):
        def init_poolmanager(self, *args, **kwargs):
            super().init_poolmanager(*args, ssl_context=ssl_context, **kwargs)

        def proxy_manager_for(self, proxy, **kwargs):
            kwargs.setdefault("ssl_context", ssl_context)
            return super().proxy_manager_for(proxy, **kwargs)

    with requests.Session() as session:
        session.mount(FORECAST_URL, WindowsTrustAdapter())
        return session.get(FORECAST_URL, params=params, timeout=30)
