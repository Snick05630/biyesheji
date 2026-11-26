clear all
clc
L0=10.0;
eps=0.0000001;
M_PI=3.1415926;
wave=xlsread('1.xlsx');
%wave =load('pressup.dat');
dt=0.020; %//数据时间点间隔s
dl=0.25*5.0;%!  //浪高仪间距m 1.51436,1.783757,
h=0.5;  %!  //水深m
T=2.398;  %! //波周期s
begin = 1000; %读入波浪数据的起始点
ending = begin+512; %读入波浪数据的终止点
flag=0.0;
while abs(flag-0.0)<0.00001
    u=9.8*T*T/2/M_PI*tanh(2*M_PI*h/L0);
    v=9.8*T*T/2/M_PI*tanh(2*M_PI*h/u); 
 if abs(v-u)<eps
     L0=v;
     flag=1.0;
 else
      L0=v-(v-u)*(v-u)/(v-2.0*u+L0);
 end 
end    
w=2*M_PI/T;
L=L0;
k=2*M_PI/L;
%wave =load('location(2).dat');
eta1  = wave(begin:ending,2);
eta2  = wave(begin:ending,3);
[m,n] = size(eta1);
%---------傅里叶变换------------------------
A1=0.0;
B1=0.0;
A2=0.0;
B2=0.0;
for i=1:m
    A1=A1+eta1(i)*cos(w*(i-1)*dt);
    B1=B1+eta1(i)*sin(w*(i-1)*dt);
    A2=A2+eta2(i)*cos(w*(i-1)*dt);
    B2=B2+eta2(i)*sin(w*(i-1)*dt);    
end 
     A1=A1/m*2.0;
     A2=A2/m*2.0;
     B1=B1/m*2.0;
     B2=B2/m*2.0;
Ai=sqrt((A2-A1*cos(k*dl)-B1*sin(k*dl))^2+(B2+A1*sin(k*dl)-B1*cos(k*dl))^2)/2.0/abs(sin(k*dl));
Ar=sqrt((A2-A1*cos(k*dl)+B1*sin(k*dl))^2+(B2-A1*sin(k*dl)-B1*cos(k*dl))^2)/2.0/abs(sin(k*dl)); 
Kr=Ar/Ai
disp('入射波是')
2*Ai
disp('反射波是')
2*Ar
