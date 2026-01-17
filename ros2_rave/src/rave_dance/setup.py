import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'rave_dance'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # Launch files
        (os.path.join('share', package_name, 'launch'),
            glob('launch/*.launch.py')),
        # Motion YAML files
        (os.path.join('share', package_name, 'motions'),
            glob('motions/*.yaml')),
        # Config files
        (os.path.join('share', package_name, 'config'),
            glob('config/*.yaml')),
    ],
    install_requires=['setuptools', 'pyyaml'],
    zip_safe=True,
    maintainer='latoff',
    maintainer_email='drpozd@gmail.com',
    description='Dance motion system for Agile Piper robot',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'dance_selector_node = rave_dance.dance_selector_node:main',
            'motion_executor = rave_dance.motion_executor:main',
            'dance_cli = rave_dance.dance_cli:main',
            'dance_api_server = rave_dance.dance_api_server:main',
            'ws_bridge = rave_dance.ws_bridge:main',
            'motion_executor_real = rave_dance.motion_executor_real:main',
        ],
    },
)
