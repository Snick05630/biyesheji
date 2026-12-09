// ExportMonitors.java
// 用途：跑完后一键导出全部监视器为 CSV（首版：层流 V2-H05-T16）
// 用法：在 STAR-CCM+ 里：文件 > 宏 > 播放宏，选这个文件（不在“工具”菜单里）
//      先把这个 .java 文件和 .sim 一起拷去工作站，放在 .sim 旁边；跑完 30 秒再播放
// 导出位置：.sim 文件所在文件夹下的 <算例名>_results 文件夹
// 注意：播放前先 Ctrl+S 保存 .sim；导出后文件夹里应有 6 个 CSV
//       （入口、No1、No2、No3、No4、波浪力X 各一个，文件名含监视器名）
// 换工况时只改下面 CASE 这一行。第一次播放若报错，把报错截图发回。

import java.io.File;
import java.util.Collection;
import star.common.*;
import star.base.neo.*;

public class ExportMonitors extends StarMacro {

  // ===== 改这里：算例名（换工况时改这一行） =====
  private static final String CASE = "V2-H05-T16_层流";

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
      try {
        String fileName = CASE + "_" + safeName(m.getPresentationName()) + ".csv";
        NeoObjectVector objs = new NeoObjectVector();
        objs.add(m);
        sim.getMonitorManager().export(new File(outDir, fileName).getAbsolutePath(), objs);
        count++;
      } catch (Exception e) {
        // 单个监视器导出失败就跳过，不中断其他导出
      }
    }
    sim.println("导出完成：" + count + " 个监视器，文件夹 " + outDir.getAbsolutePath());
  }

  private static String safeName(String s) {
    return s.replaceAll("[\\\\/:*?\"<>|]", "_");
  }
}
