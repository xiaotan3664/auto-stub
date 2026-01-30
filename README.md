# 自动化插桩

## 功能

能够根据头文件自动生成桩函数代码，并自动编译成.so文件，并对被截获的函数实现基本的打印、计时、调用栈、短路等功能。

不过，对于利用`dlopen`加载的动态库且直接用`dlsym`获取函数指针来调用的函数，不会被截获，会直接调用原函数，但该函数内部调用的其他函数可以被截获。

## 用法

### 安装
```
pip install -r requirements.txt
```

### 使用
``` shell
将`auto_stub`所在路径设置在PYTHONPATH环境变量中

# 仅生成桩代码和库, 可用于测试
python -m auto_stub <header_file>

# 多个头文件用英文逗号隔开，不能有空格, 合并生成一个桩库
python -m auto_stub <header_file0>,<header_file1>,...

# 生成桩库，并直接运行app
python -m auto_stub <header_file> <app>

# 多个头文件用英文逗号隔开，不能有空格, 合并生成一个桩库, 并直接运行app
python -m auto_stub <header_file0>,<header_file1>,... <app>
```

## 头文件(`header_file`)要求

头文件是符合C++语法的，在配置时利用注释做了一些拓展。

### 拓展说明
* 头文件行，以"#include"开头的行会放到到生成的桩代码最前面。

* 内置功能标志，以单行`/* stub: ... */`表示，`stub:`后面的`...`为配置项，多个配置项用逗号隔开, 目前支持`time`, `show`, `bypass`, `trace`, 默认开启`time`和`show`。各功能如下：
    * `time`: 对函数调用进行计时，会在函数调用前后记录时间等信息，在程序退出时打印耗时等信息, 可以在`编译标志块`中， 用`MAX_TIME_RECORD_NUM`宏定义最大记录数量，如`-DMAX_TIME_RECORD_NUM=1024`，默认是4096。
    * `show`: 打印函数调用的参数和返回值，会在函数调用前后打印函数名、参数、返回值等信息。
    * `bypass`: 不调用原函数，只调用`before块`和`after块`中的代码。注意，如果该函数有返回值，需要在`after块`中用`__ret__`来赋值。
    * `trace`: 打印函数调用栈信息，可通过定义`MAX_TRACE_LINE_NUM`宏定义最大打印深度，如`-DMAX_TRACE_LINE_NUM=10`，默认是100。

* 链接标志块, 以`/* link`为开始行，`*/`表示结束行，中间行为链接标志，每个链接标志占一行或者多个用空格隔开，可以用来引入其他链接库、特殊链接标志等。

* 编译标志块, 以`/* compile`为开始行，`*/`表示结束行，中间行为编译标志，每个编译标志占一行或者多个用空格隔开，可以用来引入其他头文件、宏定义、特殊编译标志等。

* 代码块, 以`/* code`为开始行，`*/`表示结束行，中间行为代码，可以用在before块或after块中，会原封不动地放到桩代码前面（include语句后面）。

* local块，以`/* local target_func`为开始行，`*/`表示结束行，中间行为代码，主要是用于函数内部变量声明，维护内部状态，供后面`before块`和`after块`。如果`target_func`不为空（**可用正则表达式**），对应代码会放到和`target_func`匹配函数代码最前面，否则会放到所有函数代码最前面。多个块会按声明顺序合并。注意，建议只用来声明和定义。

* before块，以`/* before target_func`为开始行，`*/`表示结束行，中间行为代码，如果`target_func`不为空（**可用正则表达式**），对应代码会在和`target_func`匹配的函数被调用前执行, 否则会放到所有函数被调用前执行。多个块会按声明顺序合并。注意，尽量不要提前返回，否则会导致后面代码无法执行，除非你知道你要做什么；该块内声明的变量仅能在`before块`中执行，无法被其他块访问，如果想保存状态，请使用`local块`。

* after块，以`/* after target_func`为开始行，`*/`表示结束行，中间行为代码，如果`target_func`不为空（**可用正则表达式**），对应代码会在和`target_func`匹配的函数被调用后执行, 否则会在所有函数被调用后执行。多个块会按声明顺序合并。此外，如果返回类型不是void, 调用结果可以用`__ret__`来访问。注意，尽量不要提前返回，否则会导致后面代码无法执行，除非你知道你要做什么；该块内声明的变量仅能在`before块`中执行，无法被其他块访问，如果想保存状态，请使用`local块`。

* 格式规则块，用在`show`功能中，针对特殊数据类型进行定义打印函数，以`/* format`为开始行，`*/`表示结束行，中间行为格式化规则，每个规则占一行，以`type: func_name`表示，`type`为需要被打印的参数类型，`func_name`为格式化函数名，实现部分可以定义在`代码块`中, 函数签名建议为`const char* func_name(type* value)`, 如果相关类型查找不到，会自动去查找其指针类型的格式化函数。也可以直接使用内置的格式化函数。内置的规则如下：
    * `int`: `format_int`
    * `char*`: `format_char_ptr`
    * `const char*`: `format_char_ptr`
    * `float`: `format_float`
    * `double`: `format_double`
    * `bool`: `format_bool`
    * `void*`: `format_ptr`
    * `const int*`: `format_ptr`
    * `size_t`: `format_llu`
    * `unsigned long long`: `format_llu`
    * `unsigned`: `format_int`


### 示例

```c
#include <stdio.h>

/* stub: time, show */
int add(int a, int b);

/* stub: time */
void* malloc(size_t size);

/* link
-lm
*/

/* compile
-std=c++17
*/

/* before
    printf("before all %s\n", __func__);
*/

/* after
    printf("after all %s\n", __func__);
*/

/* before malloc
    printf("malloc(%zu)\n", size);
*/

/* after malloc
    printf("malloc(%zu) = %p\n", size, malloc_result);
*/ 

/* local
    static int count = 0;
*/
/* before
    count ++;
*/
/* after
    printf("%s calling count=%d\n", __func__, count);
*/


/* code
static inline const char* show_int(int& value) {
    static char buf[32];
    snprintf(buf, sizeof(buf), "%d[0x%x]", value, value);
    return buf;
}
*/

/* format
int: show_int
*/

```

## 多个头文件合并规则

* 目标函数的内置功能标志会取并集
* `include`语句会按文件从左到右顺序合并, 并去重。
* `code块`如果不严格相同，会合并到一个`code块`中, 不会去重。
* `local块`、`before块`和`after块`中特定函数的代码会按文件从左到右顺序合并。通用的代码如果不严格相同，会合并到一个`code块`中, 不会去重。
* `compile块`和`link块`会按文件从左到右顺序合并, 如果重复，会以最后一个为准。
