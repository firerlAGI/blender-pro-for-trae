# 已接入的本地助手

仅在任务允许相应工具、输入和作用域时用。官方插件限定任务不启外部进程。纯评审不改材质、不创建相机。以下示例适用于允许使用本地脚本的独立 Blender 工作副本，先确认对象名和版本。助手不会自动随扩展启动。

从技能根目录的 scripts/vendor 导入下列模块。使用绝对路径临时加入 Python 搜索目录，注意同名模块缓存。建议独立进程。对象名传列表。

```python
from lathe_mesh import lathe_mesh
# 依次为底心、底外缘、外口沿、内口沿、内底外缘、内底心
verts, faces = lathe_mesh([(0,0),(.03,0),(.04,.09),(.036,.09),(.026,.005),(0,.005)], 64)
# 新空网格可调用 mesh.from_pydata(verts, [], faces)，再更新并检查法线与自交。
```

```python
import camera_frame, build_pbr_material
# 检查现有相机，坐标原点为画幅左下，顺序为左下右上。
report = camera_frame.run(objects=['Cup'], camera='Camera', safe=(.05,.05,.95,.95), vertices=True)
print(report['pass'], report['failures'])
# 只有用户要求建立相机时才创建。未传 activate 则保留原有活动机位。
fit = camera_frame.run(objects=['Cup'], create='CupCamera', projection='ORTHO', vertices=True)
# 下面操作会修改指定对象的首个材质槽，只用于需要着色的新副本。
paint = build_pbr_material.run(name='CupPaint', objects=['Cup'], preset='paint', color=(.2,.42,.37))
```

相机方法只测投影范围，不判断遮挡、美感或景深。vertices=True 需要网格。回转不能自动避免自交。材质入口支持合适的本地贴图，先检查比例、UV和通道。Blender 4.5.3 的验证仅包含回转杯体、正交相机范围、喷漆铜玻璃基础预设。其他用法按需验证。更多见[网格检查与硬表面](form.md)和[轮廓与定位点](fit.md)。
