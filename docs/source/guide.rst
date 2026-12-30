User guide
==========

Installation
------------

.. code-block:: bash

   pip install git+https://github.com/AkarisDimitry/ImgSqueezifier.git
   imgsqueezifier --dir images --recursive --size 800 600 --fit --weight 40000 --workers 4

Combine a dimension limit with a byte budget. ``--fit`` preserves the aspect ratio, ``--output-dir`` preserves the input tree, and ``--workers`` enables Python batch concurrency. By default, output names receive a ``resized_`` prefix and existing results are protected. Source changes occur only when explicitly requested and after successful output publication.

Native application
------------------

Install the OpenCV 4 development package and CMake 3.18+.

.. code-block:: bash

   cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
   cmake --build build --parallel
   build/imgsqueezifier-cpp --dir images --size 800 600 --fit --weight 40000

The C++ backend uses OpenCV encoders and decoded pixel orientation. The Python backend supports EXIF orientation, alpha-aware JPEG compositing and parallel batch workers.
