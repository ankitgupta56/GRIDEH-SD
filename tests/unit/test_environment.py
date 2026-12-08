from scripts.check_environment import check_imports, cuda_smoke_test


def test_required_imports():
    check_imports()


def test_cuda_tensor_and_convolution():
    cuda_smoke_test()
