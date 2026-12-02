def subscribers_word(count: int) -> str:
    last_two = abs(count) % 100
    last = last_two % 10

    if 11 <= last_two <= 14:
        return "подписчиков"
    if last == 1:
        return "подписчик"
    if 2 <= last <= 4:
        return "подписчика"

    return "подписчиков"