import reflex as rx

# Ports chosen so the studio never collides with other local Reflex apps (3000/8000).
config = rx.Config(app_name="studio", frontend_port=3017, backend_port=8017, telemetry_enabled=False,
                   show_built_with_reflex=False)  # R-18: no floating badge over the Studio (self-hosted, local)

