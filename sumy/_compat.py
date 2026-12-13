string_types = (bytes, str,)


def to_string(object):
    return to_unicode(object)


def to_bytes(object):
    if isinstance(object, bytes):
        return object
    elif isinstance(object, str):
        return object.encode("utf-8")
    else:
        # try encode instance to bytes
        return instance_to_bytes(object)


def to_unicode(object):
    if isinstance(object, str):
        return object
    elif isinstance(object, bytes):
        return object.decode("utf-8")
    else:
        # try decode instance to unicode
        return instance_to_unicode(object)


def instance_to_bytes(instance):
    if hasattr(instance, "__bytes__"):
        return bytes(instance)
    elif hasattr(instance, "__str__"):
        return str(instance).encode("utf-8")

    return to_bytes(repr(instance))


def instance_to_unicode(instance):
    if hasattr(instance, "__str__"):
        return str(instance)
    elif hasattr(instance, "__bytes__"):
        return bytes(instance).decode("utf-8")

    return to_unicode(repr(instance))
