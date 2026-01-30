import re
import os
from .stub_defines import *
from .stub_formatter import format_stub_code
class FunctionProto:
    def __init__(self, return_type, function_name, param_types, param_names):
        self.return_type = return_type
        self.function_name = function_name
        self.param_types = param_types
        self.param_names = param_names
        self.stub_flags = set()

    def param_str(self):
        params = ", ".join([f"{t} {n}" if '[' not in t else f"{t[:t.index('[')]} {n}{t[t.index('['):]}" for t, n in zip(self.param_types, self.param_names)])
        return params
    def value_str(self):
        values = ", ".join(self.param_names)
        return values
    def __str__(self):
        params = self.param_str()
        return f"{self.return_type} {self.function_name}({params})"

# 修复parse_header_file函数，确保返回解析结果
def parse_header_file(header_file):
    """
    解析C语言头文件，提取函数原型信息
    :param header_file: 头文件路径
    :return: 函数原型列表，每个元素是FunctionProto对象
    """
    if not os.path.exists(header_file):
        raise FileNotFoundError(f"头文件不存在: {header_file}")
        
    with open(header_file, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    return parse_header_content(content)  # 添加return语句，确保返回解析结果
        
def parse_header_content(content):
    """
    解析C语言头文件内容，提取函数原型信息
    支持多行函数声明和指针参数*在右边的情况
    :param content: 头文件内容字符串
    :return: 函数原型列表，每个元素是FunctionProto对象
    """
    # 预处理：移除注释和字符串字面量
    # 移除块注释 /* ... */
    content = re.sub(r'/\*.*?\*/', '', content, flags=re.DOTALL)
    # 移除行注释 //
    content = re.sub(r'//.*?$', '', content, flags=re.MULTILINE)
    # 移除字符串字面量 "..."
    content = re.sub(r'"(?:\\.|[^"\\])*"', '', content)
    # 移除字符字面量 '...'
    content = re.sub(r"'(?:\\.|[^'\\])*'", '', content)
    # 解决指针参数*在右边的情况，如int *arg, 或 int * arg
    content = re.sub(r"\s+\*\s*", '* ', content)
    # 归一化数组表示，如int arg [ 10 ]
    content = re.sub(r"\s+\[\s*", '[', content)
    content = re.sub(r"\s+\]\s*", ']', content)
    
    # 移除多余的换行符和空白字符，以便更好地处理多行声明
    # 保留函数声明的结构，但合并多余的空白
    content = re.sub(r'\s+', ' ', content)
    
    # 函数声明的正则表达式模式
    # 1. 修改为支持多行函数声明（通过移除多余的空白后，实际上会将多行合并为单行处理）
    # 2. 调整匹配模式以适应各种C语言函数声明格式
    # 3. 不支持函数指针类型作为参数
    function_pattern = re.compile(r'\s*([\w\s\*\[\]\(\),]+)\s+(\w+)\s*\(([^)]*)\)\s*;')
    
    functions = []
    
    for match in function_pattern.finditer(content):
        return_type_str = match.group(1).strip()
        function_name = match.group(2)
        params_str = match.group(3).strip()
        
        param_types = []
        param_names = []
        # 处理void参数
        if params_str == 'void' or not params_str:
            continue
        else:
            # 分割参数列表
            params = [s.strip() for s in params_str.split(',')]
            # 处理可能包含逗号的复杂参数类型（如函数指针）
            
            
            for param in params:
                # 分割参数类型和参数名
                param_parts = param.split()
                if not param_parts:
                    continue

                # 查找参数名（识别指针符号*的特殊处理）
                # 改进的参数解析逻辑：先找到参数名，然后参数类型是参数名之前的所有内容
                # 从后往前搜索参数名
                param_name = param_parts[-1]
                type_suffix = ""
                if '[' in param_name:
                    type_suffix = param_name[param_name.index('['):]
                    param_name = param_name[:param_name.index('[')]
                param_type = " ".join(param_parts[:-1])
                if type_suffix:
                    param_type += type_suffix

                param_types.append(param_type)
                param_names.append(param_name)
        functions.append(FunctionProto(return_type_str, function_name, param_types, param_names))
    
    return functions
    
def inject_trace(functions, before_lines):
    injected = False
    for func in functions:
        if 'trace' in func.stub_flags:
            before_lines.setdefault(func.function_name, []).append(f'__stub_print_trace("{func}");')
            injected = True
    return injected

def inject_time(functions, before_lines, after_lines):
    injected = False
    for func in functions:
        if 'time' in func.stub_flags:
            before_lines.setdefault(func.function_name, []).append(f"__stub_time_collector.record_start(__func__);")
            after_lines.setdefault(func.function_name, []).insert(0, f"__stub_time_collector.record_end();")
            injected = True
    return injected

def get_format_code(prefix, t, v):
    format_funcs = inner_format_funcs
    format_func = format_funcs.get(t, None)
    format_func_ptr = format_funcs.get(t+"*", None)
    if format_func:
        return f'printf("    {prefix}=%s\\n", {format_func}({v}));'
    elif format_func_ptr:
        return f'printf("    {prefix}=%s\\n", {format_func_ptr}(&{v}));'
    else:
        return f'printf("    {prefix}=%s\\n", {inner_default_format_func}({v}));'

def inject_show(functions, before_lines, after_lines):
    injected = False
    for func in functions:
        if 'show' in func.stub_flags:
            before_lines.setdefault(func.function_name, []).append(f'    printf("--- enter: {func} ---\\n");')
            format_code = []
            for i, (t, v) in enumerate(zip(func.param_types, func.param_names)):
                format_code.append(get_format_code(f"IN[{i}]: {t} {v}", t, v))
            output_code = [f'printf("--- exit: {func} ---\\n");']
            if func.return_type != "void":
                output_code.insert(0, get_format_code(f"    OUT: {func.return_type}", func.return_type, "__ret__"))
            before_lines.setdefault(func.function_name, []).extend(['printf("  before call\\n");']+format_code)
            after_lines.setdefault(func.function_name, []).insert(0, "\n".join(['printf("  after call\\n");']+format_code + output_code))
            injected = True
    return injected

def parse_stub_file(stub_file):
    """
    解析C语言桩函数文件，提取桩函数原型信息
    :param stub_file: 桩函数文件路径
    :return: 桩函数原型列表，每个元素是FunctionProto对象
    """
    if not os.path.exists(stub_file):
        raise FileNotFoundError(f"桩函数文件不存在: {stub_file}")
        
    include_lines = []
    stub_lines = []
    code_lines = []
    compile_lines = []
    link_lines = []
    local_lines = dict()
    before_lines = dict()
    after_lines = dict()
    format_lines = []
    stub_flags = set("show, time")
    functions = []

    current_list = stub_lines
    with open(stub_file, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            sline = line.strip()
            if sline == "" or sline.startswith('//'):
                continue
            elif sline.startswith('#include'):
                include_lines.append(sline)
                continue
            elif sline.startswith('/* stub:') and sline.endswith('*/'):
                sline = sline.replace("/* stub:", "").replace(" */", "")
                new_stub_flags= set([ s.strip() for s in sline.split(',') if s.strip() in ['time', 'show', 'bypass', "trace"]])
                if new_stub_flags != stub_flags and len(stub_lines)>0:
                    new_functions = parse_header_content("\n".join(stub_lines))
                    for func in new_functions:
                        func.stub_flags = stub_flags
                    functions.extend(new_functions)
                    stub_lines.clear()
                stub_flags = new_stub_flags
                continue
            elif sline.startswith('/*') and sline.endswith('*/'):
                continue
            elif sline.startswith('/* before'):
                target = sline.replace("/* before", "").strip()
                if target not in before_lines:
                    before_lines[target] = []
                current_list = before_lines[target]
                continue
            elif sline.startswith('/* after'):
                target = sline.replace("/* after", "").strip()
                if target not in after_lines:
                    after_lines[target] = []
                current_list = after_lines[target]
                continue
            elif sline.startswith('/* local'):
                target = sline.replace("/* local", "").strip()
                if target not in local_lines:
                    local_lines[target] = []
                current_list = local_lines[target]
                continue
            elif sline.startswith('/* code'):
                current_list = code_lines
                continue
            elif sline.startswith('/* format'):
                current_list = format_lines 
                continue
            elif sline.startswith('/* compile'):
                current_list = compile_lines
                continue
            elif sline.startswith('/* link'):
                current_list = link_lines
                continue
            elif sline.endswith('*/'):
                current_list = stub_lines
                continue
            current_list.append(line.strip("\n"))

    if len(stub_lines)>0:
        new_functions = parse_header_content("\n".join(stub_lines))
        for func in new_functions:
            func.stub_flags = stub_flags
        functions.extend(new_functions)
    format_funcs = dict([[s.strip() for s in line.split(":")] for line in format_lines])
    inner_format_funcs.update(format_funcs)
    
    compile_str = " ".join([s.strip() for s in compile_lines])
    link_str = " ".join([s.strip() for s in link_lines])
    include_lines = [s.replace(" ", "").strip() for s in include_lines]
    return (functions, include_lines, code_lines, before_lines, after_lines, local_lines), (compile_str, link_str)

def generate_stub_source(functions, include_lines, code_lines, before_lines, after_lines, local_lines, file_name="__stub__.cpp"):
    """
    生成C语言桩函数源文件
    :param functions: 函数原型列表，每个元素是FunctionProto对象
    :param include_lines: 包含指令列表，如#include <stdio.h>
    :param code_lines: 代码块列表，如桩函数实现代码
    :param before_lines: 每个函数前的注释块，键为函数名，值为注释行列表
    :param after_lines: 每个函数后的注释块，键为函数名，值为注释行列表
    :return: 生成的C语言桩函数源文件内容
    """
    if inject_show(functions, before_lines, after_lines):
        code_lines.append(show_code)
    if inject_time(functions, before_lines, after_lines):
        code_lines.append(time_code)
    if inject_trace(functions, before_lines):
        code_lines.append(trace_code)

    src_file = open(file_name,"w")
    src_file.write(stub_include)
    # 写入包含指令
    for line in include_lines:
        src_file.write(line + "\n")

    # 写入桩函数实现代码
    for line in code_lines:
        src_file.write(line + "\n")
    
    src_file.write(stub_start)
    # 写入桩函数原型
    for func in functions:
        # render jinja2 template stub_template
        local_code = []+local_lines.get("", [])
        for k in local_lines.keys():
            if re.fullmatch(k, func.function_name):
                local_code.extend(local_lines[k])
        before_code = []+before_lines.get("", [])
        for k in before_lines.keys():
            if re.fullmatch(k, func.function_name):
                before_code.extend(before_lines[k])
        after_code = []
        for k in after_lines.keys():
            if re.fullmatch(k, func.function_name):
                after_code.extend(after_lines[k])
        after_code.extend(after_lines.get("", []))

        stub_code = stub_template.render(func_name=func.function_name,
                             return_type=func.return_type,
                             param_list=func.param_str(),
                             value_list=func.value_str(),
                             bypass = "bypass" in func.stub_flags,
                             local_code = "\n".join(local_code),
                             before_code = "\n".join(before_code),
                             after_code = "\n".join(after_code),
                             )

        src_file.write(stub_code)

    src_file.write(stub_end)
    src_file.close()

def test_parse_header_content():
    """
    测试parse_header_content函数的功能
    包含多种C语言函数声明格式的测试用例
    """
    # 测试用例字符串，包含多种函数声明格式，特别增加了多行声明和指针在右侧的情况
    test_content = """
    // 基本函数声明
    int add(int a, int b);
    
    // 无参数函数
    void init();
    
    // void参数函数
    float get_value(void);
    
    // 指针参数 - *在类型后
    char* strcpy(char* dest, const char* src);
    
    // 指针参数 - *在变量前（需要支持的新情况）
    int calculate(int *ptr, int *values, int count);
    
    // 数组参数
    void process_array(int arr [ 10 ] [ 10 ], int size);
    
    // 复杂指针类型
    void** allocate_matrix(int rows, int cols);
    
    // 带const、volatile等修饰符
    const char* get_const_string(volatile int* flag);
    
    // 多行函数声明（需要支持的新情况）
    void
    multi_line_function(
        int first_param,
        double second_param,
        char *third_param,  // 这里*在中间
        const char* const *fourth_param
    );
    
    // 更多指针位置的变化
    int* get_pointer1(int *arg);
    int * get_pointer2(int* arg);
    int *get_pointer3(int * arg);
    
    // 包含数组和指针的复杂声明
    void process_data(int (*data)[10], int rows);
    """
    
    # 调用解析函数
    functions = parse_header_content(test_content)
    
    # 验证解析结果
    print("测试解析结果:")
    print(f"解析出的函数数量: {len(functions)}")
    
    # 输出每个解析出的函数
    for i, func in enumerate(functions):
        print(f"{i+1}. {func}")
    
    # 验证特定函数的解析是否正确
    # 查找多行函数声明
    multi_line_func = next((f for f in functions if f.function_name == "multi_line_function"), None)
    if multi_line_func:
        assert multi_line_func.return_type == "void", f"期望返回类型为'void'，实际为'{multi_line_func.return_type}'"
        assert len(multi_line_func.param_types) == 4, f"期望4个参数，实际为{len(multi_line_func.param_types)}个"
        print("✓ 多行函数声明解析正确")
    else:
        print("✗ 未找到multi_line_function函数")
    
    # 查找指针在右侧的函数
    calculate_func = next((f for f in functions if f.function_name == "calculate"), None)
    if calculate_func:
        assert "*" in calculate_func.param_types[0], f"期望第一个参数包含指针，实际为'{calculate_func.param_types[0]}'"
        assert "*" in calculate_func.param_types[1], f"期望第二个参数包含指针，实际为'{calculate_func.param_types[1]}'"
        assert calculate_func.param_names == ["ptr", "values", "count"], f"期望参数名为['ptr', 'values', 'count']，实际为'{calculate_func.param_names}'"
        print("✓ 指针在右侧的参数解析正确")
    else:
        print("✗ 未找到calculate函数")
    
    # 查找不同指针位置的函数
    pointer_funcs = [f for f in functions if f.function_name.startswith("get_pointer")]
    if len(pointer_funcs) == 3:
        for i, func in enumerate(pointer_funcs):
            assert "*" in func.return_type, f"{func.function_name}的返回类型应包含指针，实际为'{func.return_type}'"
            assert "*" in func.param_types[0], f"{func.function_name}的参数类型应包含指针，实际为'{func.param_types[0]}'"
        print("✓ 不同指针位置的函数解析正确")
    else:
        print(f"✗ 找到的指针函数数量不符，期望3个，实际{len(pointer_funcs)}个")
    
    print("测试完成!")

def generate_stub_lib(stub_file):
    lib_dir = "tmp"
    os.makedirs(lib_dir, exist_ok=True)
    name = os.path.basename(stub_file)
    src_file_path = os.path.join(lib_dir, name +".cpp")
    lib_file_path = os.path.join(lib_dir, name +".so")
    info, custom_flags = parse_stub_file(stub_file)
    print("generating stub source: ", src_file_path)
    generate_stub_source(*info, file_name=src_file_path)
    compile_command = f"g++ {compile_flags} {custom_flags[0]} {link_flags} {custom_flags[1]} -o {lib_file_path} {src_file_path}"
    print("compiling stub library: ", compile_command)
    ret = os.system(compile_command)
    if ret != 0:
        return None
    return lib_file_path

def merge_info(dst_info, src_info):
    functions, include_lines, code_lines, before_lines, after_lines, local_lines = dst_info
    src_functions, src_include_lines, src_code_lines, src_before_lines, src_after_lines, src_local_lines = src_info

    for line in src_include_lines:
        if line not in include_lines:
            include_lines.append(line)

    if code_lines != src_code_lines:
        code_lines.extend(src_code_lines)
    
    func_map = {func.function_name: func for func in functions}
    for func in src_functions:
        if func.function_name not in func_map:
            functions.append(func)
            func_map[func.function_name] = func
        else:
            assert str(func) == str(func_map[func.function_name]), f"函数{func.function_name}的定义不一致"
            func_map[func.function_name].stub_flags |= func.stub_flags
            before_lines.setdefault(func.function_name, []).extend(src_before_lines.get(func.function_name, []))
            after_lines.setdefault(func.function_name, []).extend(src_after_lines.get(func.function_name,[]))
            local_lines.setdefault(func.function_name, []).extend(src_local_lines.get(func.function_name,[]))

    if before_lines.setdefault("", []) != src_before_lines.setdefault("", []):
        before_lines[""].extend(src_before_lines.get("", []))

    if after_lines.setdefault("", []) != src_after_lines.setdefault("", []):
        after_lines[""].extend(src_after_lines.get("", []))

    if local_lines.setdefault("", []) != src_local_lines.setdefault("", []):
        local_lines[""].extend(src_local_lines.get("", []))

    return functions, include_lines, code_lines, before_lines, after_lines

    return (functions + src_functions, include_lines + src_include_lines, code_lines + src_code_lines, before_lines + src_before_lines, after_lines + src_after_lines)
def merge_custom_flags(custom_flags1, custom_flags2):
    return (custom_flags1[0] + " " + custom_flags2[0], custom_flags1[1] + " " + custom_flags2[1])
def generate_stub_lib_with_file_list(stub_files):
    # try:
    lib_dir = "tmp"
    os.makedirs(lib_dir, exist_ok=True)
    name = "__merged_stub__"
    src_file_path = os.path.join(lib_dir, name +".cpp")
    lib_file_path = os.path.join(lib_dir, name +".so")
    info, custom_flags = parse_stub_file(stub_files[0])
    for file in stub_files[1:]:
        new_info, new_custom_flags = parse_stub_file(file)
        info = merge_info(info, new_info)
        custom_flags = merge_custom_flags(custom_flags, new_custom_flags)
    generate_stub_source(*info, file_name=src_file_path)
    try:
        dst_file_path = os.path.join(lib_dir, "pretty" + name +".cpp")
        print("formatting stub source: ", dst_file_path)
        format_stub_code(src_file_path, dst_file_path)
        src_file_path = dst_file_path
    except:
        print("[WARN] format stub source failed: ", src_file_path)
    compile_command = f"g++ {compile_flags} {custom_flags[0]} {link_flags} {custom_flags[1]} -o {lib_file_path} {src_file_path}"
    print("compiling stub library: ", compile_command)
    ret = os.system(compile_command)
    if ret != 0:
        return None
    # except Exception as e:
    #     print("generate stub library failed: ", e)
    #     return None
    return lib_file_path
    
    

# 如果直接运行此文件，则执行测试
if __name__ == "__main__":
    # test_parse_header_content()
    #generate_stub_source(*parse_stub_file("test/stub.h"))
    generate_stub_lib("test/stub.h")
