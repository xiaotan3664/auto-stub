try:
    from .stub_core import *
except:
    from stub_core import *

import sys

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python main.py <stub_file> [<command>]")
        sys.exit(1)
    stub_file_str = sys.argv[1]
    stub_files = stub_file_str.split(",")
    stub_lib = generate_stub_lib_with_file_list(stub_files)
    if stub_lib is None:
        print("generate stub library failed!")
        sys.exit(1)
    if sys.argv[2:]:
        command = " ".join(sys.argv[2:])
        run_with_stub(stub_lib, command)
    else:
        print(f"{stub_lib} is generated!")
