Development
===========

Test and build
--------------

.. code-block:: bash

   pip install -e ".[dev,docs,examples]"
   pytest
   ruff check src tests examples main.py
   sphinx-build -W -b html docs/source docs/_build/html

Python tests validate actual JPEG, PNG and WebP byte caps, transparency, aspect ratio, atomic file publication, source retention on failures and batch traversal. Native OpenCV tests run through CTest.

Supported still formats are PNG, JPEG and WebP. Metadata is not retained by default. The source and destination must differ. Exclusive no-clobber publication requires hard links on the target filesystem.
