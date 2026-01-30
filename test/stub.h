#include<stdio.h>

/* stub: time, show */
int add(int a, int b);
/* stub: bypass, trace */
int inner_add(int a, int b);
/* stub: time */
void* malloc(size_t size);

/* link
-lm
*/

/* compile
-std=c++17
// -DMAX_TIME_RECORD_NUM=2
// -DMAX_TRACE_LINE_NUM=1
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
    printf("malloc(%zu) = %p\n", size, __ret__);
*/ 

/* before .*add
   printf("inner_add(%d, %d)\n", a, b);
*/ 

/* after inner.*
   __ret__ = a+b;
*/ 

/* local
    static int count = 0; 
*/
/* before
    count++;
*/ 

/* after
   printf("==>calling '%s', count=%d\n", __func__, count);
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
