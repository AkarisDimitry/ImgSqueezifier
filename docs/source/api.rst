API reference
=============

Python
------

.. autofunction:: imgsqueezifier.encode_image

.. autofunction:: imgsqueezifier.resize_image

.. autofunction:: imgsqueezifier.explore_directory

.. autoclass:: imgsqueezifier.EncodedImage
   :members:

.. autoclass:: imgsqueezifier.ResizeResult
   :members:

C++
---

Include ``native/include/imgsqueezifier.hpp``. Link the CMake target ``imgsqueezifier_native``. Set optional dimensions and byte limit in ``imgsqueezifier::Options``, then call ``imgsqueezifier::resize_image(source, destination, options)``. Result contains the selected dimensions, original and encoded bytes, and quality.

Both implementations measure the final encoded bytes. Quality search is bounded, and dimensions decrease until success or a one-pixel image cannot meet the constraint.
