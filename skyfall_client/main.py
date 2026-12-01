from src.controller.client_controller import ClientController
from src.service.meteorite_api_client import MeteoriteApiClient
from src.view.main_window import SkyFallApp


def main():
    app = SkyFallApp()
    controller = ClientController(
        MeteoriteApiClient(),
        app.show_result,
        app.show_analysis,
        app.show_status,
        schedule=lambda callback: app.after(0, callback),
        show_home=app.show_home,
    )
    app.connect_controller(controller)
    controller.get_home()
    app.mainloop()


if __name__ == "__main__":
    main()
