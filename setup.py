from pathlib import Path

from setuptools import find_packages, setup

ROOT = Path(__file__).parent


def read_version():
    for line in (ROOT / 'purrsync' / '__init__.py').read_text().splitlines():
        if line.startswith('__version__'):
            return line.split('=', 1)[1].strip().strip('\'"')
    raise RuntimeError('version not found')


setup(
    name='purrsync',
    version=read_version(),
    description='Terminal lyrics viewer with a lit active line and an optional waveform',
    long_description=(ROOT / 'README.md').read_text(encoding='utf-8'),
    long_description_content_type='text/markdown',
    license='MIT',
    packages=find_packages(),
    package_data={'purrsync': ['purrsync.cfg']},
    include_package_data=True,
    entry_points={'console_scripts': ['purrsync = purrsync.cli:main']},
    install_requires=['dbus-python', 'requests'],
    extras_require={'mpd': ['python-mpd2']},
    python_requires='>=3.8',
    classifiers=[
        'Programming Language :: Python :: 3',
        'License :: OSI Approved :: MIT License',
        'Operating System :: POSIX :: Linux',
        'Environment :: Console',
    ],
)
