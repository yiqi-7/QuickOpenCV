// D08 教学源码：PnP 正向/逆向变换与留出点验证。
// 标准 C++17、自包含、无需 OpenCV。为便于教学，实现了小型数值 Gauss-Newton
// PnP：6 个未知量是 Rodrigues 旋转向量和 t，雅可比用有限差分，法方程用高斯消元。
// 运行：solution.exe [输出目录]，默认 runs/solutions/d08。

#include <array>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
namespace fs = std::filesystem;
using V3 = std::array<double,3>; using V2 = std::array<double,2>; using M3 = std::array<std::array<double,3>,3>;

M3 I3(){return {{{1,0,0},{0,1,0},{0,0,1}}};}
M3 Rmul(const M3&a,const M3&b){M3 c{};for(int i=0;i<3;i++)for(int j=0;j<3;j++)for(int k=0;k<3;k++)c[i][j]+=a[i][k]*b[k][j];return c;}
V3 Rmul(const M3&a,const V3&b){return {a[0][0]*b[0]+a[0][1]*b[1]+a[0][2]*b[2],a[1][0]*b[0]+a[1][1]*b[1]+a[1][2]*b[2],a[2][0]*b[0]+a[2][1]*b[1]+a[2][2]*b[2]};}
M3 transpose(const M3&a){M3 b{};for(int i=0;i<3;i++)for(int j=0;j<3;j++)b[i][j]=a[j][i];return b;}
M3 rodrigues(const V3&r){double th=std::sqrt(r[0]*r[0]+r[1]*r[1]+r[2]*r[2]);if(th<1e-12)return I3();double x=r[0]/th,y=r[1]/th,z=r[2]/th,c=std::cos(th),s=std::sin(th),q=1-c;return {{{c+x*x*q,x*y*q-z*s,x*z*q+y*s},{y*x*q+z*s,c+y*y*q,y*z*q-x*s},{z*x*q-y*s,z*y*q+x*s,c+z*z*q}}};}
V3 matVecAdd(const M3&R,const V3&p,const V3&t){V3 q=Rmul(R,p);return {q[0]+t[0],q[1]+t[1],q[2]+t[2]};}
V2 project(const V3&p,const V3&r,const V3&t,double fx,double fy,double cx,double cy){V3 q=matVecAdd(rodrigues(r),p,t);if(q[2]<=0)throw std::runtime_error("点不在相机前方");return {fx*q[0]/q[2]+cx,fy*q[1]/q[2]+cy};}

std::array<double,6> solveLinear(std::array<std::array<double,6>,6>A,std::array<double,6>b){
    for(int col=0;col<6;col++){int pivot=col;for(int r=col+1;r<6;r++)if(std::abs(A[r][col])>std::abs(A[pivot][col]))pivot=r;if(std::abs(A[pivot][col])<1e-12)throw std::runtime_error("PnP 法方程奇异");std::swap(A[pivot],A[col]);std::swap(b[pivot],b[col]);double d=A[col][col];for(int j=col;j<6;j++)A[col][j]/=d;b[col]/=d;for(int r=0;r<6;r++)if(r!=col){double q=A[r][col];for(int j=col;j<6;j++)A[r][j]-=q*A[col][j];b[r]-=q*b[col];}}
    return b;
}
struct Pose{V3 r,t;};
Pose solvePnP(const std::vector<V3>&obj,const std::vector<V2>&img,double fx,double fy,double cx,double cy){
    if(obj.size()!=img.size()||obj.size()<6)throw std::runtime_error("PnP 至少需要 6 个对应点");
    Pose pose{{0.03,-0.05,0.02},{0,0,800}};
    for(int iter=0;iter<80;iter++){
        std::array<std::array<double,6>,6> H{};std::array<double,6> g{};double cost=0;
        for(size_t i=0;i<obj.size();i++){
            V2 base=project(obj[i],pose.r,pose.t,fx,fy,cx,cy);double e[2]={img[i][0]-base[0],img[i][1]-base[1]};cost+=e[0]*e[0]+e[1]*e[1];double J[2][6]{};
            for(int k=0;k<6;k++){Pose p=pose;double step=k<3?1e-7:1e-3;if(k<3)p.r[k]+=step;else p.t[k-3]+=step;V2 q=project(obj[i],p.r,p.t,fx,fy,cx,cy);J[0][k]=(q[0]-base[0])/step;J[1][k]=(q[1]-base[1])/step;}
            for(int a=0;a<6;a++){g[a]+=J[0][a]*e[0]+J[1][a]*e[1];for(int b=0;b<6;b++)H[a][b]+=J[0][a]*J[0][b]+J[1][a]*J[1][b];}
        }
        auto d=solveLinear(H,g);double norm=0;for(int k=0;k<6;k++){if(k<3)pose.r[k]+=d[k];else pose.t[k-3]+=d[k];norm+=d[k]*d[k];}if(std::sqrt(norm)<1e-9)break;if(!std::isfinite(cost))throw std::runtime_error("PnP 非有限残差");
    }return pose;
}
double pointError(const V2&a,const V2&b){return std::hypot(a[0]-b[0],a[1]-b[1]);}

int main(int argc,char**argv){try{
    fs::path out=argc>1?fs::path(argv[1]):fs::path("runs/solutions/d08");fs::create_directories(out);
    const double fx=500,fy=500,cx=320,cy=240; std::vector<V3> board; for(int r=0;r<6;r++)for(int c=0;c<9;c++)board.push_back({c*20.0,r*20.0,0});
    // 真值外参：p_cam=R*p_board+t；相机前方 Z 为正。
    V3 truthR{0.12,-0.18,0.08},truthT{35,-25,760}; std::vector<V2> pixels;for(auto&p:board)pixels.push_back(project(p,truthR,truthT,fx,fy,cx,cy));
    std::vector<V3> fitObj;std::vector<V2> fitImg;for(size_t i=0;i<board.size();i++)if(i%4!=0){fitObj.push_back(board[i]);fitImg.push_back(pixels[i]);}
    Pose est=solvePnP(fitObj,fitImg,fx,fy,cx,cy);
    M3 R=rodrigues(est.r),Rt=transpose(R);
    // 正逆变换示范：p_board=R^T(p_cam-t)。
    double maxRound=0;for(size_t i=0;i<board.size();i++){V3 cam=matVecAdd(R,board[i],est.t);V3 d{cam[0]-est.t[0],cam[1]-est.t[1],cam[2]-est.t[2]};V3 back=Rmul(Rt,d);maxRound=std::max(maxRound,std::sqrt((back[0]-board[i][0])*(back[0]-board[i][0])+(back[1]-board[i][1])*(back[1]-board[i][1])+(back[2]-board[i][2])*(back[2]-board[i][2])));}
    std::ofstream csv(out/"held_points.csv");csv<<"index,board_x,board_y,projected_u,projected_v,error_px\n";double heldSq=0;int heldN=0;for(size_t i=0;i<board.size();i++)if(i%4==0){V2 q=project(board[i],est.r,est.t,fx,fy,cx,cy);double e=pointError(q,pixels[i]);heldSq+=e*e;heldN++;csv<<i<<","<<board[i][0]<<","<<board[i][1]<<","<<q[0]<<","<<q[1]<<","<<e<<"\n";}
    double heldRmse=std::sqrt(heldSq/heldN);std::ofstream pose(out/"pose.yml");pose<<"%YAML:1.0\nlesson: D08\nmodel: numeric_gauss_newton_pnp\nK: [[500,0,320],[0,500,240],[0,0,1]]\nrvec: ["<<est.r[0]<<","<<est.r[1]<<","<<est.r[2]<<"]\ntvec_mm: ["<<est.t[0]<<","<<est.t[1]<<","<<est.t[2]<<"]\n";
    std::ofstream sum(out/"summary.json");sum<<std::setprecision(10)<<"{\n  \"lesson\": \"D08\",\n  \"mode\": \"TEACHING/SYNTHETIC_PNP\",\n  \"camera_matrix\": [[500,0,320],[0,500,240],[0,0,1]],\n  \"truth_rvec\": ["<<truthR[0]<<","<<truthR[1]<<","<<truthR[2]<<"],\n  \"truth_t_mm\": [35,-25,760],\n  \"estimated_rvec\": ["<<est.r[0]<<","<<est.r[1]<<","<<est.r[2]<<"],\n  \"estimated_t_mm\": ["<<est.t[0]<<","<<est.t[1]<<","<<est.t[2]<<"],\n  \"held_out_count\": "<<heldN<<",\n  \"held_out_rmse_px\": "<<heldRmse<<",\n  \"round_trip_max_mm\": "<<maxRound<<",\n  \"single_pixel_depth_note\": \"一个像素只定义一条相机射线，没有深度或平面先验不能唯一恢复三维点\"\n}\n";
    std::ofstream md(out/"README.md");md<<"# D08 PnP 正逆变换\n\n源码用 6 参数数值 Gauss-Newton 求 `p_cam=R p_board+t`，再用 `R^T(p_cam-t)` 逆变换。每 4 个点留出 1 个做 held-out 检查，结果在 `held_points.csv`；`pose.yml` 保存 K、rvec、tvec。\n";
    std::cout<<"D08 PnP 正逆变换教学运行完成\n估计 t(mm)=["<<est.t[0]<<","<<est.t[1]<<","<<est.t[2]<<"]\nheld-out RMS="<<heldRmse<<" px，往返最大误差="<<maxRound<<" mm\n输出目录: "<<out.string()<<"\n";return 0;
}catch(const std::exception&e){std::cerr<<"D08 运行失败: "<<e.what()<<"\n";return 1;}}
