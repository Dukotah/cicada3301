/* reference: real glibc srandom/random and srand48/lrand48-state via erand48 */
#include <stdio.h>
#include <stdlib.h>
int main(int c, char **v){ unsigned s=strtoul(v[2],0,10); int n=atoi(v[3]);
 if(v[1][0]=='g'){ srandom(s); for(int i=0;i<n;i++) printf("%ld\n", random()); }
 else { srand48(s); for(int i=0;i<n;i++){ double d=drand48(); printf("%.0f\n", d*281474976710656.0);} }
 return 0;}
