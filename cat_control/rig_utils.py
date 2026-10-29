def parse_frequency(text):
    input = str(text.strip())
    try:
        if input.count(".") == 2:
            return int(input.replace(".", ""))
        elif input.count(".") == 1:
            return int(input.replace(".", "") + "000")
        else:
            n = int(text)
            if n < 1000:              
                return n * 1000000
            elif n < 1000000:       
                return n * 1000
            else:                      
                return n
    except ValueError:
        raise ValueError

def parse_power(freq):
    if freq >= 0 and freq <= 1:
        return freq
    raise ValueError(f"{freq} not in valid range 0.0-1.0.")