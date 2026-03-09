"""This file and its contents are licensed under the Apache License 2.0. Please see the included NOTICE for copyright information and LICENSE for a copy of the license.
"""
import setuptools
import aixblock_labeltool
import sys

print(aixblock_labeltool.package_name, aixblock_labeltool.__version__)

# Module dependencies
requirements, dependency_links = [], []
with open('deploy/requirements.txt') as f:
    for line in f.read().splitlines():
        if line.startswith('-e git+'):
            dependency_links.append(line.replace('-e ', ''))
        else:
            requirements.append(line)

setuptools.setup(
    name=aixblock_labeltool.package_name,
    version=aixblock_labeltool.__version__,
    author='AIxBlock',
    author_email="contact@aixblock.org",
    description='AIxBlock Platform',
    long_description='',
    long_description_content_type='text/markdown',
    url='https://aixblock.org/',
    packages=setuptools.find_packages(),
    include_package_data=True,
    classifiers=[
        'Programming Language :: Python :: 3',
        'License :: OSI Approved :: Apache Software License',
        'Operating System :: OS Independent',
    ],
    install_requires=requirements,
    dependency_links=dependency_links,
    python_requires='>=3.9',
    entry_points={
        'console_scripts': [
            'aixblock-labeltool=aixblock_labeltool.server:main',
        ],
    },
    extras_require={
        'mysql': ['mysqlclient']
    }
)
