import os
def run_with_stub(stub_lib, command):
    print(f"Running command: '{command}' with stub library: {stub_lib}")
    # os.environ["LD_PRELOAD"] = stub_lib
    os.system(f"LD_PRELOAD={stub_lib} {command}")
    # del os.environ["LD_PRELOAD"]