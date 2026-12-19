"""Native TGA generation and content-addressed caching for psp2gxt."""

import hashlib
import os
import platform
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, __version__ as pillow_version


DEFAULT_CACHE_DIR = Path('.cache/texture_repack')
DEFAULT_TOOL = Path(__file__).resolve().parent / 'tools/psp2gxt/psp2gxt.exe'
CACHE_VERSION = b'rgba-tga-gxt-v1'


def save_tga(image, output):
    """Keep alpha and RGB values, including RGB under fully transparent pixels."""
    image.convert('RGBA').save(output, format='TGA', compression=None,
                               orientation=-1, id_section=b'')


def run_command(command, timeout=120, env=None, success_codes=(0,)):
    # Wine services can inherit stderr and outlive the executable. PIPE / communicate
    # would then wait for those services, even after the converter has exited.
    with tempfile.TemporaryFile() as log:
        try:
            result = subprocess.run([str(arg) for arg in command], stdout=log,
                                    stderr=log, timeout=timeout, env=env)
        except (subprocess.TimeoutExpired, OSError) as error:
            log.seek(0)
            details = log.read().decode('utf-8', errors='replace')[-8192:]
            reason = 'Timed out' if isinstance(error, subprocess.TimeoutExpired) else str(error)
            raise RuntimeError('{}: {}\n{}'.format(reason, command[0], details)) from error
        if result.returncode not in success_codes:
            log.seek(0)
            details = log.read().decode('utf-8', errors='replace')[-8192:]
            raise RuntimeError('{} exited with {}\n{}'.format(command[0], result.returncode, details))


def atomic_write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=path.name + '.', delete=False) as file:
            temporary = Path(file.name)
            file.write(data)
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def valid_gxt(data, size):
    if len(data) < 64 or data[:4] != b'GXT\0':
        return False
    count, offset, length = struct.unpack_from('<III', data, 8)
    width, height = struct.unpack_from('<HH', data, 56)
    return (count == 1 and offset >= 64 and length > 0 and
            offset + length == len(data) and (width, height) == size)


class TextureConverter:
    def __init__(self, tool_path=DEFAULT_TOOL, cache_dir=DEFAULT_CACHE_DIR, timeout=120):
        if timeout <= 0:
            raise ValueError('Conversion timeout must be positive')
        self.tool_path = Path(tool_path).resolve()
        self.cache_dir = Path(cache_dir) if cache_dir is not None else None
        self.timeout = timeout
        self.converted = 0
        self.cache_hits = 0
        self._identity = None
        self._wine = None
        self._wine_ready = False

    def _cache_key(self, image):
        if self._identity is None:
            identity = hashlib.sha256(CACHE_VERSION + pillow_version.encode('ascii'))
            identity.update(self.tool_path.read_bytes())
            self._identity = identity.digest()
        digest = hashlib.sha256(self._identity)
        digest.update(struct.pack('<II', *image.size))
        digest.update(image.tobytes())
        return digest.hexdigest()

    def _prepare_wine(self):
        if self._wine_ready:
            return
        self._wine = shutil.which('wine')
        if self._wine is None:
            raise RuntimeError('Wine was not found in PATH; psp2gxt requires Wine on this platform')
        server = Path(self._wine).resolve().with_name('wineserver')
        if not server.is_file():
            found = shutil.which('wineserver')
            if not found:
                raise RuntimeError('wineserver was not found beside wine or in PATH')
            server = Path(found)
        # Finite idle lifetime; never terminate a Wine server shared with other apps.
        # Exit 2 means another server owns the lock (e.g. the main package's
        # server is still alive when a fresh DLC subprocess reaches this point).
        # Only server startup accepts 2; encoder commands still require exit 0.
        run_command([server, '-p60'], timeout=self.timeout, success_codes=(0, 2))
        self._wine_ready = True

    def _encode_tga(self, source, output):
        command = [self.tool_path, '-i', source, '-o', output]
        if platform.system() != 'Windows':
            self._prepare_wine()
            command.insert(0, self._wine)
        run_command(command, timeout=self.timeout)

    def convert_image(self, image):
        image = image.convert('RGBA')
        cache_path = None
        if self.cache_dir is not None:
            key = self._cache_key(image)
            cache_path = self.cache_dir / key[:2] / (key + '.bin')
            try:
                record = cache_path.read_bytes()
            except FileNotFoundError:
                record = b''
            data = record[32:]
            if (record[:32] == hashlib.sha256(data).digest() and valid_gxt(data, image.size)):
                self.cache_hits += 1
                return data

        with tempfile.TemporaryDirectory(prefix='sakurasou-texture-') as directory:
            source = Path(directory) / 'input.tga'
            output = Path(directory) / 'output.gxt'
            save_tga(image, source)
            self._encode_tga(source, output)
            if not output.is_file():
                raise RuntimeError('psp2gxt did not create an output GXT')
            data = output.read_bytes()
            if not valid_gxt(data, image.size):
                raise RuntimeError('psp2gxt produced an invalid GXT for {}x{}'.format(*image.size))
        if cache_path is not None:
            atomic_write(cache_path, hashlib.sha256(data).digest() + data)
        self.converted += 1
        return data

    def convert_file(self, source, output):
        with Image.open(source) as image:
            data = self.convert_image(image)
        atomic_write(output, data)
