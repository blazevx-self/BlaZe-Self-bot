from html import escape

def channel_title_link(title: str, username: str | None, chat_id: int) -> str:
    name = escape(title)

    if username:
        href = f"https://t.me/{username.lstrip('@')}"
    else:
        href = f"https://t.me/c/{str(chat_id).removeprefix('-100')}"

    return f'<a href="{href}">{name}</a>'