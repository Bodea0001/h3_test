from typing import Annotated

from fastapi import Depends, Request

from domain.dataset import H3Dataset


def get_dataset(request: Request) -> H3Dataset:
    dataset: H3Dataset | None = getattr(request.app.state, "dataset", None)
    if dataset is None:
        raise RuntimeError("Dataset is not initialized")

    return dataset


DatasetServiceDependency = Annotated[H3Dataset, Depends(get_dataset)]
