#include<stdio.h>

/* stub: time, show */
int add(int a, int b);
/* stub: trace */
int inner_add(int a, int b);
/* stub: time */
void* malloc(size_t size);

/* link
-lm
*/

/* compile
-std=c++17
// -DMAX_TIME_RECORD_NUM=2
-DMAX_TRACE_LINE_NUM=2
*/

/* before
    printf("before all from stub1 %s\n", __func__);
*/

/* after
    printf("after all from stub1 %s\n", __func__);
*/

/* before malloc
    printf("malloc(%zu)\n", size);
*/

/* after malloc
    printf("malloc(%zu) = %p\n", size, __ret__);
*/ 

/* code
static inline const char* show_size(size_t & value) {
    static char buf[32];
    snprintf(buf, sizeof(buf), "%zu[0x%zx]", value, value);
    return buf;
}
*/

/* format
size_t: show_size
*/
