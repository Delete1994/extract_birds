# 鸟类图鉴图片提取工具

从鸟类图鉴EPUB文件中提取鸟类名称和对应的图片。

## 功能特点

- 自动解析EPUB文件(ZIP格式)
- 提取所有图片文件
- 智能识别鸟类名称(从图片alt属性、标题、figcaption等)
- 使用鸟类名称命名图片文件
- 自动处理文件名冲突
- 支持多种图片格式(JPG, PNG, GIF等)

## 安装依赖

```powershell
pip install -r requirements.txt
```

或手动安装:

```powershell
pip install beautifulsoup4 Pillow lxml
```

## 使用方法

1. 将EPUB文件放在同一目录下,命名为`Birds.epub`
2. 运行脚本:

```powershell
python extract_birds.py
```

3. 提取的图片将保存在`bird_images`文件夹中

## 输出

- 图片将保存在`bird_images`目录
- 图片文件名为鸟类名称
- 如果同名鸟类有多张图片,会自动添加序号(如: `麻雀_1.jpg`, `麻雀_2.jpg`)

## 注意事项

- 脚本会自动清理鸟类名称中的特殊字符
- 支持中文鸟类名称
- 如果无法识别鸟类名称,将使用图片原始文件名
