#include <omp.h>
#include <chrono>
#include <cmath>
#include <iostream>
#include <vector>
int main(){const long long n=12000000;std::vector<double>times;volatile double sink=0.0;
 for(int threads:{1,2,4,8}){omp_set_dynamic(0);omp_set_num_threads(threads);double total=0;auto begin=std::chrono::steady_clock::now();
  #pragma omp parallel for reduction(+:total) schedule(static) num_threads(threads)
  for(long long i=0;i<n;++i){double x=std::sin(static_cast<double>(i)*0.0007);total+=x*x+std::sqrt(x*x+1.0);}
  auto end=std::chrono::steady_clock::now();sink=total;double sec=std::chrono::duration<double>(end-begin).count();times.push_back(sec);std::cout<<threads<<" поток(ов): "<<sec<<" с; ускорение="<<times.front()/sec<<"x; контрольная сумма="<<total<<"\n";
 }return sink==0.0;
}
