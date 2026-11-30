def check_header_validity(header):
    """Verifies that header value doesn't contain leading whitespace or
    return characters. This prevents unintended header injection.

    :param header: tuple, in the format (name, value).
    """
    name, value = header

    if isinstance(value, bytes):
        pat = _CLEAN_HEADER_REGEX_BYTE
    elif isinstance(value, str):
        pat = _CLEAN_HEADER_REGEX_STR
    else:
        raise InvalidHeader(
            "Header value must be a string or bytes, got %s: %s"
            % (type(value).__name__, name)
        )
    if not pat.match(value):
        raise InvalidHeader("Invalid return character or leading space in header: %s" % name)
