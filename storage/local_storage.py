import asyncio
import uuid
from pathlib import Path
import aiofiles
from pydataui import storage


class LocalStorage:
    def __init__(self,base_dir : Path):
        self.base_dir = Path(base_dir).resolve()

    async def save(self,file_contents : bytes,
                   organization_id : uuid.UUID,
                   suffix : str):
        organization_dir = self.base_dir / str(organization_id)
        await asyncio.to_thread(
            organization_dir.mkdir,
            parents=True,
            exist_ok=True
        )
        storage_key = f"{organization_id}/{uuid.uuid4()}{suffix}"
        destination = self.base_dir / storage_key

        async with aiofiles.open(destination,"wb") as output:
            await output.write(file_contents)

        return storage_key

    async def delete(self,storage_key : str):
        destination = (self.base_dir / storage_key).resolve()

        if not destination.is_relative_to(self.base_dir):
            raise ValueError("Invalid Storage Key ...")
        
        if destination.exists():
            await asyncio.to_thread(destination.unlink)

        return destination

    async def get_path(self,storage_key : str):
        destination = (self.base_dir / storage_key).resolve()

        if not destination.is_relative_to(self.base_dir):
            raise ValueError("Invalid storage key.")

        return destination