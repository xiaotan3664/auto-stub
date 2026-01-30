def format_stub_code(input_file, output_file):
    indent = '    '
    prefix = ""
    output_file = open(output_file, 'w')
    with open(input_file, 'r') as input_file:
        for line in input_file:
            line = line.strip()
            if not line:
                continue
            if '}' in line:
                prefix = prefix[:-len(indent)]
            output_file.write(prefix + line + '\n')
            if '{' in line:
                prefix += indent
    output_file.close()

import sys
if __name__ == "__main__":
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    format_stub_code(input_file, output_file)