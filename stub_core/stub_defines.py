
stub_include= """
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
"""

stub_start= """
#ifdef __cplusplus
extern "C" {
#endif
"""

stub_end = """
#ifdef __cplusplus
} // extern "C"
#endif
"""

from jinja2 import Template
stub_template= Template("""
{{return_type}} {{func_name}}({{param_list}}) {
{{ local_code }}
{% if not bypass %}
    typedef {{return_type}} (*__stub_{{func_name}}_t)({{param_list}});
    static thread_local __stub_{{func_name}}_t __stub_original_func = nullptr; 
    if (!__stub_original_func) {
        void* symbol_addr = dlsym(RTLD_NEXT, "{{func_name}}");
        if (!symbol_addr) {
            perror(dlerror());
            exit(-1);
        }
        __stub_original_func = reinterpret_cast<__stub_{{func_name}}_t>(symbol_addr);
    }
    static thread_local bool __stub_called = false;
    if (!__stub_called) {
        __stub_called = true;
{% endif %}
        {{before_code}}
{% if not bypass %}
        __stub_called = false;
    }
    {% if return_type != "void" %}
    {{return_type}} __ret__ = __stub_original_func({{value_list}});
    {% else %}
    __stub_original_func({{value_list}});
    {% endif %}

    if (!__stub_called) {
        __stub_called = true;
{% else %}
    {% if return_type != "void" %}
    {{return_type}} __ret__;
    {% endif %}
{% endif %}
        {{after_code}}
{% if not bypass %}
        __stub_called = false;
    }
{% endif %}
    {% if return_type != "void" %}
    return __ret__;
    {% endif %}
}
""")

compile_flags = "-D_GNU_SOURCE"
link_flags = "-ldl -shared -fPIC"

time_code = """
#include <sys/time.h>
#ifndef MAX_TIME_RECORD_NUM
#define MAX_TIME_RECORD_NUM 4096
#endif
class __StubTimeCollector {
    public:
        __StubTimeCollector() {
            origin = current_time();
        }
        ~__StubTimeCollector() {
            if(index>=MAX_TIME_RECORD_NUM){
                printf("--- time record(overflowed: max %d)---\\n", MAX_TIME_RECORD_NUM);
            } else {
                printf("--- time record ---\\n");
            }
            for(size_t i = 0; i<index; i++){
                printf("[%ld] '%s' start: %lld us, end: %lld us, time: %lld us\\n", i, func[i], start[i] - origin, end[i] - origin, end[i] - start[i]);
            }
        }
        unsigned long long current_time(){
            struct timeval tv;
            gettimeofday(&tv, NULL);
            return tv.tv_sec * 1000000 + tv.tv_usec;
        }
        void record_start(const char* func_name) {
            func[index] = func_name;
            start[index]= current_time();
        }
        void record_end(){
            if(index >= MAX_TIME_RECORD_NUM){
                return;
            }
            end[index++] = current_time();
        }
    private:
    unsigned long long origin;
    size_t index = 0;
    const char* func[MAX_TIME_RECORD_NUM];
    unsigned long long start[MAX_TIME_RECORD_NUM];
    unsigned long long end[MAX_TIME_RECORD_NUM];
};
thread_local static __StubTimeCollector __stub_time_collector;
"""

show_code = """
static inline const char* format_int(int v) {
    static char buf[32];
    snprintf(buf, sizeof(buf), "%d[0x%x]", v, v);
    return buf;
}
static inline const char* format_llu(unsigned long long v) {
    static char buf[32];
    snprintf(buf, sizeof(buf), "%llu[0x%llx]", v, v);
    return buf;
}
static inline const char* format_ll(long long v) {
    static char buf[32];
    snprintf(buf, sizeof(buf), "%lld[0x%llx]", v, v);
    return buf;
}
static inline const char* format_char_ptr(char* v) {
    return v;
}
static inline const char* format_float(float v) {
    static char buf[12];
    snprintf(buf, sizeof(buf), "%f", v);
    return buf;
}
static inline const char* format_double(double v) {
    static char buf[12];
    snprintf(buf, sizeof(buf), "%f", v);
    return buf;
}
static inline const char* format_bool(bool v) {
    return v ? "true" : "false";
}

static inline const char* format_ptr(const void* v) {
    static char buf[12];
    snprintf(buf, sizeof(buf), "%p", v);
    return buf;
}

template<typename T>
static inline const char* format_default(const T& v) {
    static char buf[1024];
    snprintf(buf, sizeof(buf), "ptr:%p, size:%zu, data: [", &v, sizeof(v));
    size_t current_size = strlen(buf);
    for(size_t i = 0; i<sizeof(v); i++){
        current_size += snprintf(buf+current_size, sizeof(buf)-current_size, " 0x%02x", ((const char*)&v)[i]);
    }
    snprintf(buf+current_size, sizeof(buf)-current_size, " ]");
    return buf;
}

"""
inner_format_funcs = {
    "int": "format_int",
    "char*": "format_char_ptr",
    "const char*": "format_char_ptr",
    "float": "format_float",
    "double": "format_double",
    "bool": "format_bool",
    "void*": "format_ptr",
    "const int*": "format_ptr",
    "size_t": "format_llu",
    "unsigned long long": "format_llu",
    "unsigned": "format_int",
}
inner_default_format_func="format_default"

trace_code = """
#include <execinfo.h>
#ifndef MAX_TRACE_LINE_NUM
#define MAX_TRACE_LINE_NUM 100
#endif

void __stub_print_trace(const char* func_name)
{
    int nptrs;
    void *buffer[MAX_TRACE_LINE_NUM];
    char **strings;

    nptrs = backtrace(buffer, MAX_TRACE_LINE_NUM);
    printf("trace: %s\\n", func_name);
    printf("  backtrace() returned %d addresses\\n", nptrs);

    /* The call backtrace_symbols_fd(buffer, nptrs, STDOUT_FILENO)
        would produce similar output to the following: */

    strings = backtrace_symbols(buffer, nptrs);
    if (strings == NULL) {
        perror("backtrace_symbols");
        exit(EXIT_FAILURE);
    }

    for (size_t j = 0; j < nptrs; j++)
        printf("    %s\\n", strings[j]);
    free(strings);
}

"""