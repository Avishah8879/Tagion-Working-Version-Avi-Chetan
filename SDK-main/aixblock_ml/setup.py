# import setuptools
# import wow_ai_ml

# # print(wow_ai_ml.package_name, wow_ai_ml.__version__)

# # Readme
# with open('README.md', 'r', encoding='utf-8') as f:
#     long_description = f.read()

# # Module dependencies
# with open('requirements.txt') as f:
#     requirements = f.read().splitlines()

# setuptools.setup(
#     name="wow-ai-ml",
#     version="0.1.0.dev0",
#     author='tonyshark',
#     author_email="tonyshark@wow-ai.com",
#     description='WOW AI ML',
#     long_description=long_description,
#     long_description_content_type='text/markdown',
#     url='https://github.com/dinhminhquoi/wow-ai-ml',
#     packages=setuptools.find_packages(),
#     include_package_data=True,
#     classifiers=[
#         'Programming Language :: Python :: 3',
#         'License :: OSI Approved :: MIT License',
#         'Operating System :: OS Independent',
#     ],
#     install_requires=requirements,
#     python_requires='>=3.8',
#     # py_modules=['wow_ai_ml'],
#     entry_points={
#         'console_scripts': ['wow-ai-ml=wow_ai_ml.server:main'],
#     }
# )
import setuptools
import aixblock_ml

print(aixblock_ml.package_name, aixblock_ml.__version__)

# Readme
with open('README.md', 'r', encoding='utf-8') as f:
    long_description = f.read()

# Module dependencies
with open('requirements.txt') as f:
    requirements = f.read().splitlines()

setuptools.setup(
    name=aixblock_ml.package_name,
    version=aixblock_ml.__version__,
    author='AIxBlock',
    author_email="info@aixblock.org",
    description='AIxBlock ML backend',
    long_description=long_description,
    long_description_content_type='text/markdown',
    url='https://github.com/aixblock-3/aixblock-ml-backend',
    packages=setuptools.find_packages(),
    include_package_data=True,
    classifiers=[
        'Programming Language :: Python :: 3',
        'License :: OSI Approved :: MIT License',
        'Operating System :: OS Independent',
    ],
    install_requires=requirements,
    python_requires='>=3.9',
    entry_points={
        'console_scripts': [
            'aixblock-ml=aixblock_ml.server:main'
        ],
    }
)