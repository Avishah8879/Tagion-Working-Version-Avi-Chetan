import setuptools
import aixblock_core

print(aixblock_core.package_name, aixblock_core.__version__)

# Readme
with open('README.md', 'r', encoding='utf-8') as f:
    long_description = f.read()

# Module dependencies
with open('requirements.txt') as f:
    requirements = f.read().splitlines()

setuptools.setup(
    name=aixblock_core.package_name,
    version=aixblock_core.__version__,
    author='AIxBlock',
    author_email="info@aixblock.io",
    description='AIxBlock Core',
    long_description=long_description,
    long_description_content_type='text/markdown',
    url='https://github.com/AIxBlock-2023/aixblock-ai-dev-platform-public',
    packages=setuptools.find_packages(),
    include_package_data=True,
    classifiers=[
        'Programming Language :: Python :: 3',
        'License :: OSI Approved :: MIT License',
        'Operating System :: OS Independent',
    ],
    install_requires=requirements,
    python_requires='>=3.10',
    entry_points={
        'console_scripts': [
            'aixblock-core=aixblock_core.manage:server',
        ],
    }
)