"""Replay a model-generated call locally. No Redis connection is made."""

from importlib.metadata import version

from redis.driver_info import resolve_driver_info


def generated_call(lib_name, lib_version):
    return resolve_driver_info(lib_name=lib_name, lib_version=lib_version)


def main():
    release = version("redis")
    if release not in {"7.4.0", "7.4.1"}:
        raise SystemExit("Install redis==7.4.0 or redis==7.4.1.")

    try:
        result = generated_call("my-client", "1.2.3")
    except TypeError as error:
        if release != "7.4.0" or "required positional argument: 'driver_info'" not in str(error):
            raise
        print(f"redis {release} rejected the call ({error})")
        return

    if release != "7.4.1" or (result.name, result.lib_version) != ("my-client", "1.2.3"):
        raise SystemExit(f"Unexpected result for redis {release} ({result!r}).")
    print(f"redis {release} accepted the call ({result.name} {result.lib_version})")


if __name__ == "__main__":
    main()
