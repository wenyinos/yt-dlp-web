from flask import Flask, render_template, request, jsonify, send_file, Response
import subprocess
import os
import json
import threading
import queue
import time
import platform
import shutil
import signal
from pathlib import Path
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOADS_DIR = os.path.join(BASE_DIR, 'downloads')
COOKIES_DIR = os.path.join(BASE_DIR, 'cookies')
TASKS_FILE = os.path.join(BASE_DIR, 'tasks.json')

os.makedirs(DOWNLOADS_DIR, exist_ok=True)
os.makedirs(COOKIES_DIR, exist_ok=True)

# 存储下载任务的信息
download_tasks = {}  # {task_id: {'pid': int, 'queue': Queue, 'status': str}}
download_logs = {}

# 当前活跃的任务 ID
current_task_id = None

# yt-dlp 可执行文件名列表（按优先级排序）
YT_DLP_NAMES = [
    'yt-dlp',           # 通用名称（需要在 PATH 中）
    'yt-dlp_linux',     # Linux x86_64
    'yt-dlp_linux_aarch64',  # Linux ARM64
    'yt-dlp.exe',       # Windows
    'yt-dlp_macos',     # macOS
]

# JavaScript 运行时列表（按优先级排序）
JS_RUNTIMES = ['deno', 'node', 'bun', 'qjs']

# 全局变量存储找到的 yt-dlp 路径和版本
YT_DLP_PATH = None
YT_DLP_VERSION = None
JS_RUNTIME = None
FFMPEG_PATH = None


def find_js_runtime():
    """查找可用的 JavaScript 运行时"""
    global JS_RUNTIME

    for runtime in JS_RUNTIMES:
        path = shutil.which(runtime)
        if path:
            JS_RUNTIME = runtime
            return

    JS_RUNTIME = None


def find_ffmpeg():
    """查找 ffmpeg 和 ffprobe"""
    global FFMPEG_PATH

    ffmpeg_path = shutil.which('ffmpeg')
    ffprobe_path = shutil.which('ffprobe')

    if ffmpeg_path and ffprobe_path:
        FFMPEG_PATH = ffmpeg_path
    else:
        FFMPEG_PATH = None


def find_yt_dlp():
    """查找 yt-dlp 可执行文件"""
    global YT_DLP_PATH, YT_DLP_VERSION

    # 1. 先在项目目录下查找（优先使用项目自带的 yt-dlp）
    for name in YT_DLP_NAMES:
        path = os.path.join(BASE_DIR, name)
        if os.path.isfile(path) and os.access(path, os.X_OK):
            YT_DLP_PATH = path
            break

    # 2. 如果项目目录中没找到，再在 PATH 中查找
    if not YT_DLP_PATH:
        for name in YT_DLP_NAMES:
            path = shutil.which(name)
            if path:
                YT_DLP_PATH = path
                break

    # 3. 获取版本信息
    if YT_DLP_PATH:
        try:
            result = subprocess.run(
                [YT_DLP_PATH, '--version'],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                YT_DLP_VERSION = result.stdout.strip()
        except Exception:
            YT_DLP_VERSION = None


def check_yt_dlp_exists():
    """检查 yt-dlp 是否存在，返回状态信息"""
    if not YT_DLP_PATH:
        return {
            'exists': False,
            'error': '未找到 yt-dlp 可执行文件',
            'suggestion': f'请将 yt-dlp 可执行文件放在项目目录 ({BASE_DIR}) 下，文件名支持: {", ".join(YT_DLP_NAMES)}'
        }

    if not YT_DLP_VERSION:
        return {
            'exists': True,
            'path': YT_DLP_PATH,
            'error': '无法获取 yt-dlp 版本信息',
            'suggestion': '请检查文件是否损坏或权限是否正确'
        }

    return {
        'exists': True,
        'path': YT_DLP_PATH,
        'version': YT_DLP_VERSION
    }


# 启动时查找 yt-dlp、JavaScript 运行时和 ffmpeg
find_yt_dlp()
find_js_runtime()
find_ffmpeg()


def build_cmd(args, options=None):
    """构建 yt-dlp 命令，支持所有选项"""
    if not YT_DLP_PATH:
        raise RuntimeError('yt-dlp 可执行文件未找到')

    cmd = [YT_DLP_PATH]

    # 自动添加 JavaScript 运行时（解决 YouTube n challenge 问题）
    if JS_RUNTIME:
        cmd.extend(['--js-runtimes', JS_RUNTIME])
        cmd.extend(['--remote-components', 'ejs:github'])

    if options:
        # 网络选项
        if options.get('proxy'):
            cmd.extend(['--proxy', options['proxy']])
        if options.get('socket_timeout'):
            cmd.extend(['--socket-timeout', str(options['socket_timeout'])])
        if options.get('impersonate'):
            cmd.extend(['--impersonate', options['impersonate']])
        if options.get('force_ipv4'):
            cmd.append('-4')
        if options.get('force_ipv6'):
            cmd.append('-6')

        # 下载选项
        if options.get('concurrent_fragments'):
            cmd.extend(['-N', str(options['concurrent_fragments'])])
        if options.get('limit_rate'):
            cmd.extend(['-r', options['limit_rate']])
        if options.get('retries'):
            cmd.extend(['-R', str(options['retries'])])

        # Cookies 选项
        if options.get('cookies_file'):
            cookies_path = os.path.join(COOKIES_DIR, options['cookies_file'])
            if os.path.exists(cookies_path):
                cmd.extend(['--cookies', cookies_path])
        if options.get('cookies_from_browser'):
            cmd.extend(['--cookies-from-browser', options['cookies_from_browser']])

        # 视频格式选项
        if options.get('format'):
            cmd.extend(['-f', options['format']])
        if options.get('format_sort'):
            cmd.extend(['-S', options['format_sort']])
        if options.get('merge_output_format'):
            cmd.extend(['--merge-output-format', options['merge_output_format']])

        # 字幕选项
        if options.get('write_subs'):
            cmd.append('--write-subs')
        if options.get('write_auto_subs'):
            cmd.append('--write-auto-subs')
        if options.get('sub_format'):
            cmd.extend(['--sub-format', options['sub_format']])
        if options.get('sub_langs'):
            cmd.extend(['--sub-langs', options['sub_langs']])

        # 后处理选项
        if options.get('extract_audio'):
            cmd.append('-x')
        if options.get('audio_format'):
            cmd.extend(['--audio-format', options['audio_format']])
        if options.get('audio_quality'):
            cmd.extend(['--audio-quality', str(options['audio_quality'])])
        if options.get('embed_subs'):
            cmd.append('--embed-subs')
        if options.get('embed_thumbnail'):
            cmd.append('--embed-thumbnail')
        if options.get('embed_metadata'):
            cmd.append('--embed-metadata')
        if options.get('remux_video'):
            cmd.extend(['--remux-video', options['remux_video']])

        # 缩略图选项
        if options.get('write_thumbnail'):
            cmd.append('--write-thumbnail')

        # 文件系统选项
        if options.get('restrict_filenames'):
            cmd.append('--restrict-filenames')
        if options.get('write_description'):
            cmd.append('--write-description')
        if options.get('write_info_json'):
            cmd.append('--write-info-json')

    cmd.extend(args)
    return cmd


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/favicon.svg')
def favicon():
    return send_file(
        os.path.join(BASE_DIR, 'templates', 'favicon.svg'),
        mimetype='image/svg+xml'
    )


@app.route('/api/status')
def get_status():
    """获取 yt-dlp 状态"""
    status = check_yt_dlp_exists()
    # 添加平台信息
    status['platform'] = platform.system().lower()
    status['arch'] = platform.machine()

    # 添加 JavaScript 运行时信息
    if JS_RUNTIME:
        status['js_runtime'] = JS_RUNTIME
        status['js_runtime_path'] = shutil.which(JS_RUNTIME)
    else:
        status['js_runtime'] = None
        status['js_runtime_warning'] = '未找到 JavaScript 运行时，YouTube 等网站可能无法正常下载。建议安装 deno、node、bun 或 qjs'

    # 添加 ffmpeg 信息
    if FFMPEG_PATH:
        status['ffmpeg'] = True
        status['ffmpeg_path'] = FFMPEG_PATH
    else:
        status['ffmpeg'] = False
        status['ffmpeg_warning'] = '未找到 ffmpeg/ffprobe，无法下载高清视频、提取音频或进行后处理。建议安装 ffmpeg'

    return jsonify(status)


@app.route('/api/upload-cookies', methods=['POST'])
def upload_cookies():
    """上传 cookies 文件"""
    if 'cookies' not in request.files:
        return jsonify({'error': '没有选择文件'}), 400

    file = request.files['cookies']
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400

    if file:
        filename = secure_filename(file.filename)
        filepath = os.path.join(COOKIES_DIR, filename)
        file.save(filepath)
        return jsonify({
            'success': True,
            'filename': filename,
            'message': f'Cookies 文件已上传: {filename}'
        })

    return jsonify({'error': '上传失败'}), 400


@app.route('/api/cookies')
def list_cookies():
    """列出已上传的 cookies 文件"""
    try:
        files = []
        for f in os.listdir(COOKIES_DIR):
            filepath = os.path.join(COOKIES_DIR, f)
            if os.path.isfile(filepath):
                files.append(f)
        return jsonify(files)
    except Exception as e:
        return jsonify({'error': f'获取文件列表失败: {str(e)}'}), 500


@app.route('/api/info', methods=['POST'])
def get_video_info():
    """获取视频信息，支持单个视频和播放列表"""
    data = request.get_json()
    url = data.get('url', '').strip()
    options = data.get('options', {})

    if not url:
        return jsonify({'error': 'URL不能为空'}), 400

    try:
        # 先尝试获取播放列表信息（使用 --flat-playlist）
        cmd = build_cmd(['--dump-json', '--flat-playlist', '--no-download', url], options)
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

        if result.returncode != 0:
            return jsonify({'error': f'获取视频信息失败: {result.stderr}'}), 400

        # 解析输出（每行一个 JSON）
        lines = result.stdout.strip().split('\n')
        entries = []
        for line in lines:
            line = line.strip()
            if line:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

        if not entries:
            return jsonify({'error': '未找到视频信息'}), 400

        # 判断是单个视频还是播放列表
        first_entry = entries[0]

        # 如果是播放列表（多个条目）
        if len(entries) > 1 or first_entry.get('_type') == 'playlist':
            playlist_info = {
                'is_playlist': True,
                'title': first_entry.get('playlist_title', first_entry.get('title', '未知播放列表')),
                'uploader': first_entry.get('playlist_uploader', first_entry.get('uploader', '未知')),
                'count': first_entry.get('playlist_count', len(entries)),
                'entries': []
            }

            for entry in entries:
                video_entry = {
                    'id': entry.get('id', ''),
                    'title': entry.get('title', '未知'),
                    'duration': entry.get('duration', 0),
                    'duration_string': entry.get('duration_string', ''),
                    'thumbnail': entry.get('thumbnails', [{}])[0].get('url', '') if entry.get('thumbnails') else '',
                    'url': entry.get('url', entry.get('webpage_url', ''))
                }
                playlist_info['entries'].append(video_entry)

            return jsonify(playlist_info)

        # 单个视频 - 获取详细格式信息
        cmd = build_cmd(['--dump-json', '--no-download', url], options)
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)

        if result.returncode != 0:
            return jsonify({'error': f'获取视频信息失败: {result.stderr}'}), 400

        info = json.loads(result.stdout)

        video_info = {
            'is_playlist': False,
            'title': info.get('title', '未知'),
            'duration': info.get('duration', 0),
            'uploader': info.get('uploader', '未知'),
            'thumbnail': info.get('thumbnail', ''),
            'description': info.get('description', '')[:200] if info.get('description') else '',
            'view_count': info.get('view_count', 0),
            'like_count': info.get('like_count', 0),
            'formats': []
        }

        if 'formats' in info:
            # 用于去重的字典，key 是分辨率，value 是最佳格式
            resolution_map = {}

            for fmt in info['formats']:
                vcodec = fmt.get('vcodec', 'none')
                resolution = fmt.get('resolution', '未知')

                # 只处理有视频流的格式，跳过纯音频
                if vcodec == 'none' or resolution == 'audio only':
                    continue

                # 如果分辨率未知，也跳过
                if resolution == '未知' or not resolution:
                    continue

                format_info = {
                    'format_id': fmt.get('format_id', ''),
                    'ext': fmt.get('ext', ''),
                    'resolution': resolution,
                    'filesize': fmt.get('filesize', 0),
                    'format_note': fmt.get('format_note', ''),
                    'vcodec': vcodec,
                    'acodec': fmt.get('acodec', 'none'),
                    'fps': fmt.get('fps', 0),
                    'tbr': fmt.get('tbr', 0)
                }

                # 同一分辨率只保留码率最高的
                if resolution not in resolution_map or (format_info['tbr'] or 0) > (resolution_map[resolution]['tbr'] or 0):
                    resolution_map[resolution] = format_info

            # 按分辨率排序（从高到低）
            sorted_formats = sorted(
                resolution_map.values(),
                key=lambda x: int(x['resolution'].split('x')[1]) if 'x' in x['resolution'] else 0,
                reverse=True
            )

            video_info['formats'] = sorted_formats[:15]  # 最多显示 15 个

        # 获取可用字幕
        if 'subtitles' in info:
            video_info['subtitles'] = list(info['subtitles'].keys())
        if 'automatic_captions' in info:
            video_info['auto_subtitles'] = list(info['automatic_captions'].keys())[:10]

        return jsonify(video_info)

    except subprocess.TimeoutExpired:
        return jsonify({'error': '请求超时，请检查URL是否正确'}), 400
    except Exception as e:
        return jsonify({'error': f'发生错误: {str(e)}'}), 500


def save_task_state(task_id, pid, status='running'):
    """保存任务状态到文件"""
    tasks = {}
    if os.path.exists(TASKS_FILE):
        try:
            with open(TASKS_FILE, 'r') as f:
                tasks = json.load(f)
        except:
            pass

    tasks[task_id] = {
        'pid': pid,
        'status': status,
        'timestamp': time.time()
    }

    with open(TASKS_FILE, 'w') as f:
        json.dump(tasks, f)


def remove_task_state(task_id):
    """从文件中移除任务状态"""
    if not os.path.exists(TASKS_FILE):
        return

    try:
        with open(TASKS_FILE, 'r') as f:
            tasks = json.load(f)

        if task_id in tasks:
            del tasks[task_id]

        with open(TASKS_FILE, 'w') as f:
            json.dump(tasks, f)
    except:
        pass


def get_running_task():
    """获取当前正在运行的任务"""
    global current_task_id

    if not os.path.exists(TASKS_FILE):
        return None

    try:
        with open(TASKS_FILE, 'r') as f:
            tasks = json.load(f)

        for task_id, info in tasks.items():
            pid = info.get('pid')
            if pid:
                # 检查进程是否还在运行
                try:
                    os.kill(pid, 0)
                    # 进程存在，检查是否是 yt-dlp
                    current_task_id = task_id
                    return task_id
                except OSError:
                    # 进程不存在，清理
                    remove_task_state(task_id)

    except:
        pass

    return None


@app.route('/api/download', methods=['POST'])
def download_video():
    """开始下载视频，返回任务 ID"""
    global current_task_id

    # 检查是否有正在运行的任务
    if current_task_id and current_task_id in download_tasks:
        task = download_tasks[current_task_id]
        if task.get('status') == 'running':
            return jsonify({'error': '已有下载任务正在运行，请等待完成或取消'}), 400

    data = request.get_json()
    url = data.get('url', '').strip()
    options = data.get('options', {})

    if not url:
        return jsonify({'error': 'URL不能为空'}), 400

    # 生成任务 ID
    task_id = str(int(time.time() * 1000))
    current_task_id = task_id
    download_logs[task_id] = queue.Queue()
    download_tasks[task_id] = {'status': 'running', 'pid': None}

    # 设置输出路径
    output_template = options.get('output_template', '%(title)s.%(ext)s')
    args = ['--newline', '-o', os.path.join(DOWNLOADS_DIR, output_template), url]

    cmd = build_cmd(args, options)

    # 在后台线程中运行下载
    def run_download():
        global current_task_id
        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )

            # 保存进程 PID
            download_tasks[task_id]['pid'] = process.pid
            save_task_state(task_id, process.pid, 'running')

            for line in iter(process.stdout.readline, ''):
                if line:
                    download_logs[task_id].put(line.strip())

            process.wait()

            if process.returncode == 0:
                download_logs[task_id].put('__DONE__')
                download_tasks[task_id]['status'] = 'completed'
            elif process.returncode == -15 or process.returncode == -9:  # SIGTERM or SIGKILL
                download_logs[task_id].put('__CANCELLED__')
                download_tasks[task_id]['status'] = 'cancelled'
            else:
                download_logs[task_id].put(f'__ERROR__:下载失败，退出码: {process.returncode}')
                download_tasks[task_id]['status'] = 'error'

        except Exception as e:
            download_logs[task_id].put(f'__ERROR__:{str(e)}')
            download_tasks[task_id]['status'] = 'error'
        finally:
            remove_task_state(task_id)
            if current_task_id == task_id:
                current_task_id = None

    thread = threading.Thread(target=run_download, daemon=True)
    thread.start()

    return jsonify({
        'success': True,
        'task_id': task_id,
        'message': '下载已开始'
    })


@app.route('/api/download/cancel', methods=['POST'])
def cancel_download():
    """取消当前下载任务"""
    global current_task_id

    if not current_task_id or current_task_id not in download_tasks:
        return jsonify({'error': '没有正在运行的下载任务'}), 400

    task = download_tasks[current_task_id]
    pid = task.get('pid')

    if pid:
        try:
            # 发送 SIGTERM 信号终止进程
            os.kill(pid, signal.SIGTERM)
            time.sleep(0.5)

            # 如果还在运行，发送 SIGKILL
            try:
                os.kill(pid, 0)
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass

        except OSError:
            pass

    # 清理任务状态
    task['status'] = 'cancelled'
    remove_task_state(current_task_id)

    if current_task_id in download_logs:
        download_logs[current_task_id].put('__CANCELLED__')

    return jsonify({'success': True, 'message': '下载已取消'})


@app.route('/api/download/status')
def get_download_status():
    """获取当前下载任务状态"""
    task_id = get_running_task()

    if task_id:
        return jsonify({
            'active': True,
            'task_id': task_id
        })
    else:
        return jsonify({'active': False})


@app.route('/api/download-stream/<task_id>')
def download_stream(task_id):
    """Server-Sent Events 流式输出下载日志"""
    def generate():
        if task_id not in download_logs:
            yield f"data: {json.dumps({'error': '任务不存在'})}\n\n"
            return

        q = download_logs[task_id]

        while True:
            try:
                line = q.get(timeout=1)

                if line == '__DONE__':
                    yield f"data: {json.dumps({'done': True, 'message': '下载完成'})}\n\n"
                    break
                elif line == '__CANCELLED__':
                    yield f"data: {json.dumps({'cancelled': True, 'message': '下载已取消'})}\n\n"
                    break
                elif line.startswith('__ERROR__:'):
                    error_msg = line[9:]
                    yield f"data: {json.dumps({'error': error_msg})}\n\n"
                    break
                else:
                    yield f"data: {json.dumps({'log': line})}\n\n"

            except queue.Empty:
                # 发送心跳保持连接
                yield f": heartbeat\n\n"

    return Response(
        generate(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no'
        }
    )


@app.route('/api/downloads')
def list_downloads():
    """列出已下载的文件"""
    try:
        files = []
        for f in os.listdir(DOWNLOADS_DIR):
            filepath = os.path.join(DOWNLOADS_DIR, f)
            if os.path.isfile(filepath):
                files.append({
                    'name': f,
                    'size': os.path.getsize(filepath)
                })
        return jsonify(files)
    except Exception as e:
        return jsonify({'error': f'获取文件列表失败: {str(e)}'}), 500


@app.route('/api/downloads/<filename>')
def download_file(filename):
    """下载文件到客户端"""
    filepath = os.path.join(DOWNLOADS_DIR, filename)
    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=True)
    return jsonify({'error': '文件不存在'}), 404


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)
