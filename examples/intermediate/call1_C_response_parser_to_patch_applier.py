def check_header_validity(header):
    """Verifies that header value doesn't contain leading whitespace or
    return characters. This prevents unintended header injection.

    :param header: tuple, in the format (name, value).
    """
    name, value = header

    if isinstance(value, bytes):
        pat = _CLEAN_HEADER_REGEX_BYTE
    else:
        pat = _CLEAN_HEADER_REGEX_STR
        if not isinstance(value, str):
            value = str(value)
    if not pat.match(value):
        raise InvalidHeader("Invalid return character or leading space in header: %s" % name)
