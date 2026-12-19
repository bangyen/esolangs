/* Caballo: the most characters the shorter of the tree and the lookup takes,
   over every table of N inputs.

   A lookup costs its boundaries alone (4 a rise, 5 a fall, a d an entry), a
   tree's body adds over its halves.  Per (first bit, last bit, boundaries,
   ones) the DP keeps the dearest two distinct tables' bodies, from all 65,536
   16-row tables up, so a subtable never pairs with itself.  Tables with at
   most half ones cover both polarities.  The shared route can only lower the
   maximum.

       cc -O3 -o race race.c
       ./race 5        # 222; 401, 746, 1417, 2751 at n = 6..9, 10 s at n = 9
       ./race 10       # 5398, 150 s
*/
#include <stdio.h>
#include <stdlib.h>
#define NEG (-100000)
typedef struct{int a,b;}P;
static void put(P*u,int x){if(x>u->a){u->b=u->a;u->a=x;}else if(x>u->b)u->b=x;}
static int node(unsigned t,int h){unsigned full=(1ULL<<(1<<h))-1;if(t==full)return h;int half=1<<(h-1);unsigned low=(1u<<half)-1,z=t>>half&low,o=t&low;
 if(z==o)return 1+node(z,h-1);if(!z)return 2+node(o,h-1);if(!o)return 7+node(z,h-1);return 12+node(o,h-1)+node(z,h-1);}
int main(int c,char**v){int N=atoi(v[1]),S=16;P*f[2][2];
 for(int i=0;i<4;i++){P*p=f[i>>1][i&1]=malloc(sizeof(P)*16*17);for(int j=0;j<16*17;j++)p[j]=(P){NEG,NEG};}
 for(unsigned t=1;t<65535;t++)put(&f[t>>15][t&1][__builtin_popcount((t^t>>1)&0x7fff)*17+__builtin_popcount(t)],node(t,4));
 for(int h=5;h<=N;h++){int s=S,t=2*s;P*g[2][2];
  for(int i=0;i<4;i++){P*p=g[i>>1][i&1]=malloc(sizeof(P)*t*(t+1));for(int j=0;j<t*(t+1);j++)p[j]=(P){NEG,NEG};}
  for(int a=0;a<2;a++)for(int m=0;m<2;m++)for(int z=0;z<2;z++){P*L=f[a][m];
   for(int b=0;b<s;b++)for(int o=0;o<=s;o++){P x=L[b*(s+1)+o];if(x.a<0)continue;
    /* beside a constant, or twice the same */
    for(int k=0;k<2;k++){int w=k?12+h-1:7; if(z==0){put(&g[a][k][(b+(m!=k))*(t+1)+o+k*s],w+x.a);put(&g[a][k][(b+(m!=k))*(t+1)+o+k*s],w+x.b);
      w=k?12+h-1:2;put(&g[k][m][(b+(a!=k))*(t+1)+o+k*s],w+x.a);put(&g[k][m][(b+(a!=k))*(t+1)+o+k*s],w+x.b);}}
    if(z==0){P*u=&g[a][m][(2*b+(m!=a))*(t+1)+2*o];put(u,1+x.a);put(u,1+x.b);}
    for(int p=0;p<2;p++){P*R=f[p][z];P*G=g[a][z]+(b+(m!=p))*(t+1)+o;
     for(int d=0;d<s;d++){P*Y=R+d*(s+1),*U=G+d*(t+1);for(int q=0;q<=s;q++){P y=Y[q];if(y.a<0)continue;P*u=U+q;
       if(a==p&&m==z&&b==d&&o==q){if(x.b>=0){put(u,12+x.a+x.b);put(u,12+x.a+x.b);}}
       else if(12+x.a+y.a>u->b){put(u,12+x.a+y.a);int n=x.a+y.b>x.b+y.a?x.a+y.b:x.b+y.a;if(n>=0)put(u,12+n);}}}}}}
  for(int i=0;i<4;i++){free(f[i>>1][i&1]);f[i>>1][i&1]=g[i>>1][i&1];}S=t;}
 int best=0,at[5]={0};
 for(int pol=0;pol<2;pol++)for(int i=0;i<4;i++)for(int b=0;b<S;b++)for(int o=0;o<=S/2;o++){int x=f[i>>1][i&1][b*(S+1)+o].a;if(x<0||!b)continue;
  int tr=(pol?10:8)+N+x,rb=b+((i>>1)^pol),lk=(S-1)+4*((rb+1)/2)+5*(rb/2)+16*N-10,w=tr<lk?tr:lk;if(w>best)best=w,at[0]=tr,at[1]=lk,at[2]=rb,at[3]=o,at[4]=pol;}
 printf("n=%d bound %d (tree %d lookup %d) boundaries %d of %d ones %d pol %d\n",N,best,at[0],at[1],at[2],S,at[3],at[4]);}
