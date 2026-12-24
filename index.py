from __future__ import annotations

import json
import math
import os
import subprocess
import webbrowser
from concurrent.futures import Future, ThreadPoolExecutor
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.request import urlopen

import pygame
from Server.accountstest import (
    AccountDataError,
    AccountStoreError,
    AuthenticationError,
    authenticate,
    save_account,
)

WIDTH = 1120
HEIGHT = 760
MIN_WIDTH = WIDTH
MIN_HEIGHT = HEIGHT
VERSIONS = ("26.3", "More versions Coming Soon")
NAV_ITEMS = ("HOME", "COSMETICS", "GET A SPONSORSHIP")

INK = (38, 29, 18)
PAPER = (247, 231, 190)
MUTED = (211, 193, 151)
GREEN = (105, 151, 57)
GREEN_HOVER = (126, 174, 70)
SPONSORSHIP_URL = os.getenv(
    "TRAKCLIENT_SPONSORSHIP_URL",
    "https://github.com/sponsors/RedCube_",
)
PRICES_URL = os.getenv(
    "TRAKCLIENT_PRICES_URL",
    "http://127.0.0.1:8000/Prices.json",
)


def fetch_cosmetic_prices() -> dict[str, int | float]:
    with urlopen(PRICES_URL, timeout=5) as response:
        prices = json.loads(response.read().decode("utf-8"))

    if not isinstance(prices, dict):
        raise ValueError("Prices.json must contain a JSON object")

    for name, price in prices.items():
        if (
            not isinstance(name, str)
            or not isinstance(price, (int, float))
            or isinstance(price, bool)
            or (isinstance(price, float) and not math.isfinite(price))
        ):
            raise ValueError("Prices.json must map cosmetic names to finite numbers")

    return prices


def parse_currency(value: object) -> Decimal:
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError) as error:
        raise ValueError("Currency and cosmetic prices must be numeric.") from error
    if not amount.is_finite() or amount < 0:
        raise ValueError("Currency and cosmetic prices must be finite and non-negative.")
    return amount


def format_currency(amount: Decimal) -> str:
    formatted = format(amount, "f")
    if "." in formatted:
        formatted = formatted.rstrip("0").rstrip(".")
    return formatted or "0"


def parse_owned_cosmetic_ids(value: object) -> set[str]:
    if not isinstance(value, str):
        raise ValueError("CosmeticOwnedID must be a string.")
    if value == "01":
        return {"0", "1"}
    if not value.strip():
        return set()

    owned_ids = {item.strip() for item in value.split(",") if item.strip()}
    if any(not item.isdigit() for item in owned_ids):
        raise ValueError("CosmeticOwnedID must contain comma-separated numeric IDs.")
    return owned_ids


def serialize_owned_cosmetic_ids(owned_ids: set[str]) -> str:
    return ",".join(sorted(owned_ids, key=int))


def tile_texture(
    target: pygame.Surface,
    texture: pygame.Surface,
    rect: pygame.Rect,
    *,
    scale: int = 1,
) -> None:
    if scale != 1:
        texture = pygame.transform.scale(
            texture,
            (texture.get_width() * scale, texture.get_height() * scale),
        )
    for y in range(rect.top, rect.bottom, texture.get_height()):
        for x in range(rect.left, rect.right, texture.get_width()):
            target.blit(texture, (x, y))


def textured_panel(
    target: pygame.Surface,
    texture: pygame.Surface,
    rect: pygame.Rect,
) -> None:
    panel = pygame.Surface(rect.size)
    tile_texture(panel, texture, panel.get_rect(), scale=6)
    target.blit(panel, rect)
    pygame.draw.rect(target, (50, 37, 21), rect, 3)
    pygame.draw.rect(target, (210, 181, 126), rect.inflate(-6, -6), 1)


def textured_field(
    target: pygame.Surface,
    texture: pygame.Surface,
    rect: pygame.Rect,
    border: tuple[int, int, int],
) -> None:
    panel = pygame.Surface(rect.size)
    tile_texture(panel, texture, panel.get_rect(), scale=2)
    target.blit(panel, rect)
    pygame.draw.rect(target, border, rect, 3)
    pygame.draw.rect(target, (236, 214, 167), rect.inflate(-6, -6), 1)


def draw_textured_button(
    target: pygame.Surface,
    font: pygame.font.Font,
    label: str,
    rect: pygame.Rect,
    mouse: tuple[int, int],
    normal_texture: pygame.Surface,
    hover_texture: pygame.Surface,
) -> None:
    hovered = rect.collidepoint(mouse)
    texture = hover_texture if hovered else normal_texture
    textured_field(target, texture, rect, (48, 35, 23))
    draw_text(target, font, label, rect.center, PAPER, center=True)


def draw_text(
    target: pygame.Surface,
    font: pygame.font.Font,
    text: str,
    position: tuple[int, int],
    color: tuple[int, int, int] = PAPER,
    *,
    center: bool = False,
    shadow: bool = True,
) -> pygame.Rect:
    image = font.render(text, False, color)
    rect = image.get_rect()
    if center:
        rect.center = position
    else:
        rect.topleft = position
    if shadow:
        target.blit(font.render(text, False, (35, 28, 20)), rect.move(2, 3))
    target.blit(image, rect)
    return rect


def draw_wrapped_text(
    target: pygame.Surface,
    font: pygame.font.Font,
    text: str,
    position: tuple[int, int],
    max_width: int,
    color: tuple[int, int, int] = PAPER,
) -> pygame.Rect:
    lines = []
    current_line = ""
    for word in text.split():
        candidate = (current_line + " " + word).strip()
        if current_line and font.size(candidate)[0] > max_width:
            lines.append(current_line)
            current_line = word
        else:
            current_line = candidate
    if current_line:
        lines.append(current_line)

    line_height = font.get_linesize()
    for index, line in enumerate(lines):
        draw_text(target, font, line, (position[0], position[1] + index * line_height), color)
    return pygame.Rect(
        position,
        (max((font.size(line)[0] for line in lines), default=0), len(lines) * line_height),
    )


def draw_home(
    screen: pygame.Surface,
    blocks: dict[str, pygame.Surface],
    fonts: dict[str, pygame.font.Font],
    mouse: tuple[int, int],
    username: str,
    version: str,
    focused: bool,
    status: str,
) -> tuple[pygame.Rect, pygame.Rect, pygame.Rect]:
    draw_text(screen, fonts["heading"], "Welcome to TrakClient, " + username, (294, 150))
    draw_text(screen, fonts["body"], "The client made for trapping :D", (296, 188), MUTED)

    hero = pygame.Rect(286, 230, 790, 225)
    textured_panel(screen, blocks["hero"], hero)
    draw_text(screen, fonts["small"], "V1.0.0", (316, 258), (220, 194, 136))
    draw_text(screen, fonts["hero"], "TrakClient 26.3", (316, 296))
    play_rect = pygame.Rect(hero.centerx - 168, hero.bottom - 82, 336, 66)
    draw_textured_button(
        screen,
        fonts["button"],
        "PLAY MINECRAFT",
        play_rect,
        mouse,
        blocks["emerald_ore"],
        blocks["diamond_ore"],
    )
    profile = pygame.Rect(286, 478, 383, 124)
    version_card = pygame.Rect(686, 478, 390, 124)
    textured_panel(screen, blocks["profile"], profile)
    textured_panel(screen, blocks["version"], version_card)
    draw_text(screen, fonts["small"], "WANT TO EARN MONEY FROM MAKING MINECRAFT VIDEOS?", (304, 492), (235, 208, 160))
    sponsorship_rect = pygame.Rect(303, 521, 348, 54)
    draw_textured_button(
        screen,
        fonts["button"],
        "GET A SPONSORSHIP",
        sponsorship_rect,
        mouse,
        blocks["emerald_ore"],
        blocks["diamond_ore"],
    )
    draw_text(screen, fonts["small"], "GAME VERSION", (704, 492), (235, 208, 160))
    version_rect = pygame.Rect(703, 521, 355, 54)
    textured_field(screen, blocks["smooth_stone"], version_rect, (151, 120, 77))
    draw_text(screen, fonts["body"], version, (version_rect.x + 12, version_rect.y + 15), PAPER, shadow=False)
    draw_text(screen, fonts["body"], "v", (version_rect.right - 30, version_rect.y + 13), PAPER)


    draw_text(screen, fonts["small"], status, (hero.centerx, hero.bottom - 10), MUTED, center=True, shadow=False)
    return sponsorship_rect, version_rect, play_rect


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
    pygame.display.set_caption("Minecraft Launcher")
    clock = pygame.time.Clock()
    asset_dir = Path(__file__).resolve().parent
    block_dir = asset_dir / "block"
    oak = pygame.image.load(asset_dir / "oak.jpg").convert()
    block_names = {
        "sidebar": "deepslate_bricks.png",
        "hero": "copper_block.png",
        "profile": "deepslate_bricks.png",
        "version": "deepslate_bricks.png",
        "bricks": "bricks.png",
        "copper": "copper_block.png",
        "emerald": "emerald_ore.png",
        "emerald_ore": "stone_bricks.png",
        "diamond_ore": "redstone_block.png",
        "smooth_stone": "mossy_stone_bricks.png",
        "nether": "deepslate_bricks.png",
        "red_nether": "deepslate_bricks.png",
        "moss": "mossy_stone_bricks.png",
        "content": "deepslate_bricks.png",
    }
    blocks = {
        name: pygame.image.load(block_dir / filename).convert()
        for name, filename in block_names.items()
    }
    font_path = asset_dir / "Minecraft.ttf"
    fonts = {
        "hero": pygame.font.Font(font_path, 36),
        "heading": pygame.font.Font(font_path, 27),
        "button": pygame.font.Font(font_path, 20),
        "body": pygame.font.Font(font_path, 16),
        "small": pygame.font.Font(font_path, 12),
    }

    username = ""
    version_index = 0
    focused = False
    active_page = "HOME"
    status = ""
    hit_boxes: dict[str, pygame.Rect] = {}
    price_executor = ThreadPoolExecutor(max_workers=1)
    prices_future: Future[dict[str, int | float]] | None = None
    cosmetic_prices: dict[str, int | float] = {}
    cosmetics_status = ""
    cosmetics_scroll = 0
    login_password = ""
    login_focus = "username"
    login_status = "Sign in to view and purchase cosmetics."
    account: dict[str, object] | None = None
    currency = Decimal("0")
    owned_cosmetic_ids: set[str] = set()

    def sign_in() -> None:
        nonlocal account, currency, owned_cosmetic_ids, login_status
        if not username or not login_password:
            login_status = "Enter both your username and password."
            return
        try:
            signed_in_account = authenticate(username, login_password)
            signed_in_currency = parse_currency(signed_in_account.get("Currency"))
            signed_in_owned_ids = parse_owned_cosmetic_ids(
                signed_in_account.get("CosmeticOwnedID")
            )
        except (
            AccountDataError,
            AccountStoreError,
            AuthenticationError,
            ValueError,
        ) as error:
            login_status = "Sign-in failed: " + str(error)
            return

        account = signed_in_account
        currency = signed_in_currency
        owned_cosmetic_ids = signed_in_owned_ids
        login_status = "Signed in as " + username + "."

    def purchase_cosmetic(index: int, name: str, price: int | float) -> None:
        nonlocal currency, cosmetics_status
        if account is None:
            return

        cosmetic_id = str(index)
        if cosmetic_id in owned_cosmetic_ids:
            cosmetics_status = "You already own " + name + "."
            return
        try:
            cost = parse_currency(price)
        except ValueError as error:
            cosmetics_status = str(error)
            return
        if currency < cost:
            cosmetics_status = "Not enough currency to purchase " + name + "."
            return

        previous_currency = account.get("Currency")
        previous_owned_ids = account.get("CosmeticOwnedID")
        updated_currency = currency - cost
        owned_cosmetic_ids.add(cosmetic_id)
        account["Currency"] = format_currency(updated_currency)
        account["CosmeticOwnedID"] = serialize_owned_cosmetic_ids(owned_cosmetic_ids)
        try:
            save_account(username, login_password, account)
        except (AccountDataError, AccountStoreError, AuthenticationError) as error:
            owned_cosmetic_ids.remove(cosmetic_id)
            account["Currency"] = previous_currency
            account["CosmeticOwnedID"] = previous_owned_ids
            cosmetics_status = "Could not save purchase: " + str(error)
            return

        currency = updated_currency
        cosmetics_status = "Purchased " + name + "."

    running = True
    while running:
        if prices_future is not None and prices_future.done():
            try:
                cosmetic_prices = prices_future.result()
                cosmetics_status = (
                    "No cosmetics found."
                    if not cosmetic_prices
                    else "Owned cosmetics are marked OWNED."
                )
            except (OSError, UnicodeDecodeError, ValueError) as error:
                cosmetic_prices = {}
                cosmetics_status = "Could not load prices: " + str(error)
            finally:
                prices_future = None

        mouse = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.VIDEORESIZE:
                width = max(MIN_WIDTH, event.w)
                height = max(MIN_HEIGHT, event.h)
                screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if account is None:
                    if hit_boxes.get("login_username", pygame.Rect(0, 0, 0, 0)).collidepoint(event.pos):
                        login_focus = "username"
                    elif hit_boxes.get("login_password", pygame.Rect(0, 0, 0, 0)).collidepoint(event.pos):
                        login_focus = "password"
                    elif hit_boxes.get("login_submit", pygame.Rect(0, 0, 0, 0)).collidepoint(event.pos):
                        login_focus = None
                        sign_in()
                    else:
                        login_focus = None
                else:
                    focused = False
                    if hit_boxes.get("version", pygame.Rect(0, 0, 0, 0)).collidepoint(event.pos):
                        version_index = (version_index + 1) % len(VERSIONS)
                        status = "Selected " + VERSIONS[version_index] + "."
                    if hit_boxes.get("go_sponsorship", pygame.Rect(0, 0, 0, 0)).collidepoint(event.pos):
                        active_page = "GET A SPONSORSHIP"
                    if hit_boxes.get("play", pygame.Rect(0, 0, 0, 0)).collidepoint(event.pos):
                        if active_page == "HOME":
                            result = subprocess.run(
                                "launch.bat",
                                shell=True,
                                cwd=Path(__file__).resolve().parent,
                            )
                            status = (
                                "Minecraft launch script completed."
                                if result.returncode == 0
                                else "Minecraft launch script failed with exit code "
                                + str(result.returncode)
                                + "."
                            )
                    if hit_boxes.get("open_sponsorship", pygame.Rect(0, 0, 0, 0)).collidepoint(event.pos):
                        if webbrowser.open(SPONSORSHIP_URL):
                            status = "Opening the sponsorship page..."
                        else:
                            status = "Could not open the sponsorship page."
                    for index, (name, price) in enumerate(cosmetic_prices.items()):
                        if hit_boxes.get("purchase_" + str(index), pygame.Rect(0, 0, 0, 0)).collidepoint(event.pos):
                            purchase_cosmetic(index, name, price)
                            break
                    for item in NAV_ITEMS:
                        if hit_boxes.get("nav_" + item, pygame.Rect(0, 0, 0, 0)).collidepoint(event.pos):
                            active_page = item
                            if item == "COSMETICS":
                                cosmetic_prices = {}
                                cosmetics_scroll = 0
                                cosmetics_status = "Loading prices from the server..."
                                if prices_future is not None:
                                    prices_future.cancel()
                                prices_future = price_executor.submit(fetch_cosmetic_prices)
            elif event.type == pygame.MOUSEWHEEL and account is not None and active_page == "COSMETICS":
                cosmetics_scroll = max(0, cosmetics_scroll - event.y)
            elif event.type == pygame.KEYDOWN:
                if account is None:
                    if event.key == pygame.K_TAB:
                        login_focus = "password" if login_focus == "username" else "username"
                    elif event.key == pygame.K_RETURN:
                        sign_in()
                    elif login_focus == "username":
                        if event.key == pygame.K_BACKSPACE:
                            username = username[:-1]
                        elif event.unicode.isprintable() and len(username) < 64:
                            username += event.unicode
                    elif login_focus == "password":
                        if event.key == pygame.K_BACKSPACE:
                            login_password = login_password[:-1]
                        elif event.unicode.isprintable() and len(login_password) < 64:
                            login_password += event.unicode
                elif focused:
                    if event.key == pygame.K_BACKSPACE:
                        username = username[:-1]
                    elif event.key == pygame.K_RETURN:
                        focused = False
                    elif event.unicode.isprintable() and len(username) < 16:
                        username += event.unicode

        hit_boxes = {}
        width, height = screen.get_size()
        screen.fill((24, 19, 13))
        inner = pygame.Rect(12, 12, width - 24, height - 24)
        tile_texture(screen, oak, inner)
        pygame.draw.rect(screen, (30, 27, 24), inner, 4)

        draw_text(screen, fonts["heading"], "MINECRAFT", (36, 24), PAPER)
        draw_text(screen, fonts["small"], "JAVA EDITION - LAUNCHER", (39, 57), MUTED, shadow=False)
        if account is not None:
            draw_text(
                screen,
                fonts["small"],
                "SIGNED IN: " + username,
                (width - 280, 34),
                MUTED,
                shadow=False,
            )
        pygame.draw.line(screen, (91, 68, 41), (32, 82), (width - 32, 82), 2)

        sidebar = pygame.Rect(32, 101, 220, height - 133)
        textured_panel(screen, blocks["sidebar"], sidebar)
        draw_text(screen, fonts["small"], "MENU", (52, 121), (220, 194, 136))
        for index, item in enumerate(NAV_ITEMS):
            nav_rect = pygame.Rect(46, 154 + index * 58, 192, 44)
            if account is None:
                textured_field(screen, blocks["smooth_stone"], nav_rect, (48, 35, 23))
                nav_color = MUTED
            elif active_page == item:
                textured_field(screen, blocks["emerald_ore"], nav_rect, (50, 69, 34))
                nav_color = PAPER
            elif nav_rect.collidepoint(mouse):
                textured_field(screen, blocks["moss"], nav_rect, (48, 35, 23))
                nav_color = PAPER
            else:
                textured_field(screen, blocks["smooth_stone"], nav_rect, (48, 35, 23))
                nav_color = PAPER
            draw_text(screen, fonts["body"], item, (nav_rect.x + 12, nav_rect.y + 13), nav_color, shadow=False)
            hit_boxes["nav_" + item] = nav_rect
        draw_text(screen, fonts["small"], "Made by RedCube_", (51, height - 69), MUTED, shadow=False)
        pygame.draw.line(screen, (91, 68, 41), (48, height - 89), (235, height - 89), 1)

        if account is None:
            content = pygame.Rect(286, 150, width - 330, height - 195)
            textured_panel(screen, blocks["content"], content)
            draw_text(screen, fonts["heading"], "SIGN IN", (content.x + 28, content.y + 30))

            form_width = min(460, content.width - 64)
            form_left = content.centerx - form_width // 2
            username_label_y = content.y + 132
            username_rect = pygame.Rect(form_left, username_label_y + 24, form_width, 52)
            password_label_y = username_rect.bottom + 28
            password_rect = pygame.Rect(form_left, password_label_y + 24, form_width, 52)
            submit_rect = pygame.Rect(content.centerx - 130, password_rect.bottom + 34, 260, 56)

            draw_text(screen, fonts["body"], "USERNAME", (form_left, username_label_y), MUTED)
            textured_field(
                screen,
                blocks["smooth_stone"],
                username_rect,
                GREEN if login_focus == "username" else (48, 35, 23),
            )
            draw_text(
                screen,
                fonts["body"],
                username or "Enter username",
                (username_rect.x + 14, username_rect.y + 16),
                PAPER if username else MUTED,
                shadow=False,
            )

            draw_text(screen, fonts["body"], "PASSWORD", (form_left, password_label_y), MUTED)
            textured_field(
                screen,
                blocks["smooth_stone"],
                password_rect,
                GREEN if login_focus == "password" else (48, 35, 23),
            )
            draw_text(
                screen,
                fonts["body"],
                "*" * min(len(login_password), 32) or "Enter password",
                (password_rect.x + 14, password_rect.y + 16),
                PAPER if login_password else MUTED,
                shadow=False,
            )

            draw_textured_button(
                screen,
                fonts["button"],
                "SIGN IN",
                submit_rect,
                mouse,
                blocks["emerald_ore"],
                blocks["diamond_ore"],
            )
            draw_text(
                screen,
                fonts["small"],
                login_status,
                (content.x + 30, content.bottom - 28),
                MUTED,
                shadow=False,
            )
            hit_boxes["login_username"] = username_rect
            hit_boxes["login_password"] = password_rect
            hit_boxes["login_submit"] = submit_rect
        elif active_page == "HOME":
            sponsorship_rect, version_rect, play_rect = draw_home(
                screen, blocks, fonts, mouse, username, VERSIONS[version_index], focused, status
            )
            hit_boxes["go_sponsorship"] = sponsorship_rect
            hit_boxes["version"] = version_rect
            hit_boxes["play"] = play_rect
        else:
            content = pygame.Rect(286, 150, width - 330, height - 195)
            textured_panel(screen, blocks["content"], content)
            draw_text(screen, fonts["heading"], active_page, (content.x + 28, content.y + 30))
            status_position = (content.x + 30, content.y + 222)
            if active_page == "COSMETICS":
                draw_text(
                    screen,
                    fonts["body"],
                    "CURRENCY: " + format_currency(currency),
                    (content.right - 240, content.y + 36),
                    (220, 194, 136),
                    shadow=False,
                )
                list_top = content.y + 88
                visible_count = max(1, (content.bottom - 34 - list_top) // 68)
                max_scroll = max(0, len(cosmetic_prices) - visible_count)
                cosmetics_scroll = min(cosmetics_scroll, max_scroll)
                visible_items = list(cosmetic_prices.items())[
                    cosmetics_scroll : cosmetics_scroll + visible_count
                ]

                if not cosmetic_prices and not cosmetics_status.startswith("Could not"):
                    draw_text(
                        screen,
                        fonts["body"],
                        cosmetics_status or "Loading prices from the server...",
                        (content.x + 30, list_top + 8),
                        PAPER,
                    )
                else:
                    for offset, (name, price) in enumerate(visible_items):
                        index = cosmetics_scroll + offset
                        row = pygame.Rect(
                            content.x + 24,
                            list_top + offset * 68,
                            content.width - 48,
                            60,
                        )
                        textured_field(screen, blocks["smooth_stone"], row, (48, 35, 23))
                        name_text = name
                        name_width = row.width - 218
                        while name_text and fonts["body"].size(name_text)[0] > name_width:
                            name_text = name_text[:-1]
                        if name_text != name:
                            name_text = name_text[:-3] + "..." if len(name_text) > 3 else "..."
                        draw_text(
                            screen,
                            fonts["body"],
                            name_text,
                            (row.x + 14, row.y + 8),
                            PAPER,
                            shadow=False,
                        )
                        draw_text(
                            screen,
                            fonts["small"],
                            "Price: " + str(price),
                            (row.x + 14, row.y + 34),
                            MUTED,
                            shadow=False,
                        )
                        purchase_rect = pygame.Rect(row.right - 166, row.y + 8, 152, 44)
                        if str(index) in owned_cosmetic_ids:
                            draw_text(
                                screen,
                                fonts["body"],
                                "OWNED",
                                purchase_rect.center,
                                GREEN_HOVER,
                                center=True,
                                shadow=False,
                            )
                        else:
                            draw_textured_button(
                                screen,
                                fonts["small"],
                                "PURCHASE",
                                purchase_rect,
                                mouse,
                                blocks["emerald_ore"],
                                blocks["diamond_ore"],
                            )
                            hit_boxes["purchase_" + str(index)] = purchase_rect

                draw_text(
                    screen,
                    fonts["small"],
                    cosmetics_status,
                    (content.x + 30, content.bottom - 28),
                    MUTED,
                    shadow=False,
                )
            elif active_page == "GET A SPONSORSHIP":
                sponsorship_text = draw_wrapped_text(
                    screen,
                    fonts["body"],
                    "Anyone can get a sponsorship, for your first 1000 users you get the money for anything they buy inside of the client, after that you get 30% of the money they spend.",
                    (content.x + 30, content.y + 112),
                    content.width - 60,
                    PAPER,
                )
                sponsorship_rect = pygame.Rect(
                    content.x + 30,
                    sponsorship_text.bottom + 24,
                    374,
                    58,
                )
                draw_textured_button(
                    screen,
                    fonts["button"],
                    "OPEN SPONSORSHIP PAGE",
                    sponsorship_rect,
                    mouse,
                    blocks["emerald_ore"],
                    blocks["diamond_ore"],
                )
                hit_boxes["open_sponsorship"] = sponsorship_rect
                status_position = (content.x + 30, sponsorship_rect.bottom + 12)
            draw_text(screen, fonts["small"], status, status_position, MUTED, shadow=False)

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    price_executor.shutdown(wait=False)


if __name__ == "__main__":
    main()