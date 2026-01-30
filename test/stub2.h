#include<stdio.h>

/* stub: bypass */
int inner_add(int a, int b);

/* link
-lm
*/

/* compile
-std=c++17
// -DMAX_TIME_RECORD_NUM=2
// -DMAX_TRACE_LINE_NUM=1
*/

/* before
    printf("before all from stub2 %s\n", __func__);
*/

/* after
    printf("after all from stub2 %s\n", __func__);
*/

/* after inner_add
    __ret__ = a+b;
*/ 

/* code
static inline const char* show_int(int& value) {
    static char buf[32];
    snprintf(buf, sizeof(buf), "<%d[0x%x]>", value, value);
    return buf;
}
*/

/* format
int: show_int
*/
