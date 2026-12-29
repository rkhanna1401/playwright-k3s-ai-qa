"""The top toolbar and the side menu, present on every page."""

from __future__ import annotations

from playwright.sync_api import Locator, Page


class Toolbar:
    def __init__(self, page: Page) -> None:
        self.page = page
        root = page.locator("mat-toolbar.navbar-toolbar")
        self.side_menu_button: Locator = root.get_by_role("button", name="Open Sidenav")
        # Shown on wide screens only; phones reach the account through the side menu.
        self.account_button: Locator = root.get_by_role("button", name="Show/hide account menu")
        self.basket_button: Locator = root.get_by_role("button", name="Show the shopping cart")

    def open_side_menu(self, *, touch: bool = False) -> SideMenu:
        # tap() sends a touch event and needs a context with has_touch, as phone profiles have.
        if touch:
            self.side_menu_button.tap()
        else:
            self.side_menu_button.click()
        return SideMenu(self.page)


class SideMenu:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.root: Locator = page.locator("mat-sidenav").get_by_role("navigation")
        self.login_link: Locator = self.root.get_by_role("link", name="Go to login page")


class LoginPage:
    PATH = "/#/login"

    def __init__(self, page: Page) -> None:
        self.page = page
        self.heading: Locator = page.get_by_role("heading", name="Login", level=1)
        self.email: Locator = page.get_by_role("textbox", name="Text field for the login email")
        self.password: Locator = page.get_by_role("textbox", name="Text field for the login password")
        # exact: "Login with Passkey" also contains "Login".
        self.submit: Locator = page.get_by_role("button", name="Login", exact=True)
