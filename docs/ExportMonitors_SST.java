// ExportMonitors_SST.java
// 用途：跑完后一键导出全部监视器为 CSV（v2，修 2026-12-07 报错）
// 用法：在 STAR-CCM+ 里：文件 > 宏 > 播放宏，选这个文件（不在“工具”菜单里）
//      先把这个 .java 文件和 .sim 一起拷去工作站，放在 .sim 旁边；跑完 30 秒再播放
// 导出位置：.sim 文件所在文件夹下的 <算例名>_results 文件夹
// 注意：播放前先 Ctrl+S 保存 .sim；导出后文件夹里应有 6 个 CSV
//       （入口、No1、No2、No3、No4、波浪力X 各一个，文件名含监视器名）
// 换工况时只改下面 CASE 这一行。
// v1 的 3 处错（2026-12-07 工作站报错截图）：
//   1) 缺 import star.base.report.*，Monitor / PlotableMonitor 找不到符号；
//   2) new NeoObjectVector() 无参构造在 2406 里不存在，要传 Object[]；
//   3) MonitorManager.export 在 2406 里是 3 个参数：export(文件路径, 分隔符, 监视器集合)，
//      v1 只传了 2 个参数，所以“找不到合适的方法”。
// v2 按报错里给出的 3 参数签名改写：export(路径, ",", 集合)。
// 我电脑上没有 STAR-CCM+，这版没法先替你试跑；如果还报错，别自己改代码，
// 用录制法：文件 > 宏 > 开始录制，手动导出一个监视器，停止录制，把录好的 .java 发我，我按它改。

import java.io.File;
import java.util.ArrayList;
import java.util.Collection;
import star.common.*;
import star.base.neo.*;
import star.base.report.*;

public class ExportMonitors_SST extends StarMacro {

  // ===== 改这里：算例名（换工况时改这一行） =====
  private static final String CASE = "V2-H05-T16_2ndOrder_dt0004_SST";

  public void execute() {
    Simulation sim = getActiveSimulation();

    // 输出文件夹：.sim 所在目录下的 <算例名>_results；没保存过就用当前目录
    String simPath = sim.getSessionPath();
    File outDir;
    if (simPath == null || simPath.isEmpty()) {
      outDir = new File(CASE + "_results");
    } else {
      outDir = new File(new File(simPath).getParent(), CASE + "_results");
    }
    outDir.mkdirs();

    // 导出全部监视器，不用一个个写名字
    Collection<Monitor> monitors = sim.getMonitorManager().getMonitors();
    int count = 0;
    for (Monitor m : monitors) {
      if (!(m instanceof PlotableMonitor)) {
        continue;
      }
      try {
        String fileName = CASE + "_" + safeName(m.getPresentationName()) + ".csv";
        String filePath = new File(outDir, fileName).getAbsolutePath();
        Collection<PlotableMonitor> one = new ArrayList<PlotableMonitor>();
        one.add((PlotableMonitor) m);
        sim.getMonitorManager().export(filePath, ",", one);
        count++;
      } catch (Exception e) {
        sim.println("导出失败，跳过：" + m.getPresentationName() + " - " + e.getMessage());
      }
    }
    sim.println("导出完成：" + count + " 个监视器，文件夹 " + outDir.getAbsolutePath());
  }

  private static String safeName(String s) {
    return s.replaceAll("[\\\\/:*?\"<>|]", "_");
  }
}
