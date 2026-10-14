def parse_frequency(text):
    input = str(text.strip())
    try:
        if input.count(".") == 2:
            return int(input.replace(".", ""))
        elif input.count(".") == 1:
            return int(input.replace(".", "") + "000")
        else:
            return int(input)
    except ValueError:
        raise ValueError