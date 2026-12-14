import datetime
import typing

import strawberry
from uoishelpers.gqlpermissions import OnlyForAuthentized
from uoishelpers.gqlpermissions.LoadDataExtension import LoadDataExtension
from uoishelpers.gqlpermissions.RbacProviderExtension import RbacProviderExtension
from uoishelpers.gqlpermissions.UserAccessControlExtension import UserAccessControlExtension
from uoishelpers.gqlpermissions.UserRoleProviderExtension import UserRoleProviderExtension
from uoishelpers.resolvers import (
    DeleteError,
    InsertError,
    InputModelMixin,
    PageResolver,
    UpdateError,
    VectorResolver,
    createInputs2,
)

from src.GraphTypeDefinitions.ApplicationInfo import ApplicationInfo
from src.GraphTypeDefinitions.BaseGQLModel import BaseGQLModel, IDType

ActivityGQLModel = typing.Annotated['ActivityGQLModel', strawberry.lazy('.ActivityGQLModel')]
ActivityInputFilter = typing.Annotated['ActivityInputFilter', strawberry.lazy('.ActivityGQLModel')]

# Role (roletype.name) potrebne pro jednotlive operace. Kazda zmena ma vlastni vstupni typ
# s jen povolenymi poli a vlastni seznam roli; presun typu ve strome je citlivejsi nez uprava popisku.
ROLES_ACTIVITY_TYPE_INSERT = ['administrátor']
ROLES_ACTIVITY_TYPE_UPDATE = ['administrátor', 'plánovací administrátor']  # pouze name, label, description
ROLES_ACTIVITY_TYPE_MOVE = ['administrátor']  # zmena rodice (parent_id)
ROLES_ACTIVITY_TYPE_DELETE = ['administrátor']


@createInputs2
class ActivityTypeInputFilter:
    id: IDType
    path: str
    name: str
    label: str
    description: str
    parent_id: IDType


@strawberry.federation.type(keys=['id'], description='Entity representing an ActivityType')
class ActivityTypeGQLModel(BaseGQLModel):
    LoaderName = 'ActivityTypeModel'

    path: typing.Optional[str] = strawberry.field(default=None, description='Materialized path', permission_classes=[OnlyForAuthentized])
    name: typing.Optional[str] = strawberry.field(default=None, description='Internal name of the activity type', permission_classes=[OnlyForAuthentized])
    label: typing.Optional[str] = strawberry.field(default=None, description='Display name of the activity type', permission_classes=[OnlyForAuthentized])
    description: typing.Optional[str] = strawberry.field(default=None, description='Description of the activity type', permission_classes=[OnlyForAuthentized])
    parent_id: typing.Optional[IDType] = strawberry.field(default=None, description='Parent activity type id', permission_classes=[OnlyForAuthentized])

    # Pozn.: ScalarResolver cte cizi klic pres getattr(self, ...), ale na instanci je hodnota None
    # (skutecna data jsou v self._dbdata), proto vztah resolvujeme pres get_db_value.
    @strawberry.field(
        description='Parent activity type',
        permission_classes=[OnlyForAuthentized],
    )
    async def parent(self, info: ApplicationInfo) -> typing.Optional['ActivityTypeGQLModel']:
        parent_id = self.get_db_value('parent_id')
        if parent_id is None:
            return None
        return await ActivityTypeGQLModel.resolve_reference(info=info, id=parent_id)

    children: typing.List['ActivityTypeGQLModel'] = strawberry.field(
        description='Child activity types',
        permission_classes=[OnlyForAuthentized],
        resolver=VectorResolver['ActivityTypeGQLModel'](fkey_field_name='parent_id', whereType=ActivityTypeInputFilter),
    )
    activities: typing.List[ActivityGQLModel] = strawberry.field(
        description='Activities of this type',
        permission_classes=[OnlyForAuthentized],
        resolver=VectorResolver[ActivityGQLModel](fkey_field_name='activity_type_id', whereType=ActivityInputFilter),
    )


@strawberry.interface(description='ActivityType queries')
class ActivityTypeQuery:
    activity_type_by_id: typing.Optional[ActivityTypeGQLModel] = strawberry.field(
        description='Get an activity type by id',
        permission_classes=[OnlyForAuthentized],
        resolver=ActivityTypeGQLModel.load_with_loader,
    )
    activity_type_page: typing.List[ActivityTypeGQLModel] = strawberry.field(
        description='Get a page of activity types',
        permission_classes=[OnlyForAuthentized],
        resolver=PageResolver[ActivityTypeGQLModel](whereType=ActivityTypeInputFilter),
    )


@strawberry.input(description='Input type for creating an ActivityType')
class ActivityTypeInsertGQLModel(InputModelMixin):
    getLoader = ActivityTypeGQLModel.getLoader

    id: typing.Optional[IDType] = strawberry.field(description='ActivityType id', default=None)
    path: typing.Optional[str] = strawberry.field(description='Materialized path', default=None)
    name: typing.Optional[str] = strawberry.field(description='Internal name', default=None)
    label: typing.Optional[str] = strawberry.field(description='Display name', default=None)
    description: typing.Optional[str] = strawberry.field(description='Description', default=None)
    parent_id: typing.Optional[IDType] = strawberry.field(description='Parent activity type id', default=None)
    createdby_id: strawberry.Private[IDType] = None
    rbacobject_id: strawberry.Private[IDType] = None


@strawberry.input(description='Input type for updating the descriptive data of an ActivityType (name, label, description only)')
class ActivityTypeUpdateGQLModel:
    id: IDType = strawberry.field(description='ActivityType id')
    lastchange: datetime.datetime = strawberry.field(description='Timestamp')
    name: typing.Optional[str] = strawberry.field(description='Internal name', default=strawberry.UNSET)
    label: typing.Optional[str] = strawberry.field(description='Display name', default=strawberry.UNSET)
    description: typing.Optional[str] = strawberry.field(description='Description', default=strawberry.UNSET)
    changedby_id: strawberry.Private[IDType] = None


@strawberry.input(description='Input type for moving an ActivityType in the tree (changes the parent only)')
class ActivityTypeMoveGQLModel:
    id: IDType = strawberry.field(description='ActivityType id')
    lastchange: datetime.datetime = strawberry.field(description='Timestamp')
    parent_id: typing.Optional[IDType] = strawberry.field(description='New parent activity type id', default=strawberry.UNSET)
    changedby_id: strawberry.Private[IDType] = None


@strawberry.input(description='Input type for deleting an ActivityType')
class ActivityTypeDeleteGQLModel:
    id: IDType = strawberry.field(description='ActivityType id')
    lastchange: datetime.datetime = strawberry.field(description='Last change timestamp')


@strawberry.interface(description='ActivityType mutations')
class ActivityTypeMutation:
    @strawberry.mutation(
        description='Insert an ActivityType',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[InsertError, ActivityTypeGQLModel](roles=ROLES_ACTIVITY_TYPE_INSERT),
            UserRoleProviderExtension[InsertError, ActivityTypeGQLModel](),
            RbacProviderExtension[InsertError, ActivityTypeGQLModel](),
            LoadDataExtension[InsertError, ActivityTypeGQLModel](getLoader=ActivityTypeGQLModel.getLoader, primary_key_name='parent_id'),
        ],
    )
    async def activity_type_insert(
        self,
        info: ApplicationInfo,
        activity_type: ActivityTypeInsertGQLModel,
        db_row: typing.Any,
        rbacobject_id: IDType,
        user_roles: typing.List[dict],
    ) -> typing.Union[ActivityTypeGQLModel, InsertError[ActivityTypeGQLModel]]:
        activity_type.rbacobject_id = rbacobject_id
        service = info.ServiceCtx.Services.ActivityTypeService
        return await service.ExecuteServiceMethod(
            service.Create(ctx=info.ServiceCtx, entity=activity_type),
            Error=service.CreateErrorCallback(
                ErrorClass=InsertError[ActivityTypeGQLModel],
                code='9f6d73c2-3b6d-4b28-a13c-1c7e7c5a1001',
                location='activity_type_insert',
                _input=activity_type,
            ),
            OK=ActivityTypeGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Update name, label and description of an ActivityType',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[UpdateError, ActivityTypeGQLModel](roles=ROLES_ACTIVITY_TYPE_UPDATE),
            UserRoleProviderExtension[UpdateError, ActivityTypeGQLModel](),
            RbacProviderExtension[UpdateError, ActivityTypeGQLModel](),
            LoadDataExtension[UpdateError, ActivityTypeGQLModel](),
        ],
    )
    async def activity_type_update(
        self,
        info: ApplicationInfo,
        activity_type: ActivityTypeUpdateGQLModel,
        db_row: typing.Any,
        rbacobject_id: IDType,
        user_roles: typing.List[dict],
    ) -> typing.Union[ActivityTypeGQLModel, UpdateError[ActivityTypeGQLModel]]:
        service = info.ServiceCtx.Services.ActivityTypeService
        return await service.ExecuteServiceMethod(
            service.Update(ctx=info.ServiceCtx, entity=activity_type),
            Error=service.CreateErrorCallback(
                ErrorClass=UpdateError[ActivityTypeGQLModel],
                code='9f6d73c2-3b6d-4b28-a13c-1c7e7c5a1002',
                location='activity_type_update',
                _input=activity_type,
                _entity=ActivityTypeGQLModel.from_dataclass(db_row),
            ),
            OK=ActivityTypeGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Move an ActivityType in the tree (change its parent)',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[UpdateError, ActivityTypeGQLModel](roles=ROLES_ACTIVITY_TYPE_MOVE),
            UserRoleProviderExtension[UpdateError, ActivityTypeGQLModel](),
            RbacProviderExtension[UpdateError, ActivityTypeGQLModel](),
            LoadDataExtension[UpdateError, ActivityTypeGQLModel](),
        ],
    )
    async def activity_type_move(
        self,
        info: ApplicationInfo,
        activity_type: ActivityTypeMoveGQLModel,
        db_row: typing.Any,
        rbacobject_id: IDType,
        user_roles: typing.List[dict],
    ) -> typing.Union[ActivityTypeGQLModel, UpdateError[ActivityTypeGQLModel]]:
        service = info.ServiceCtx.Services.ActivityTypeService
        return await service.ExecuteServiceMethod(
            service.Update(ctx=info.ServiceCtx, entity=activity_type),
            Error=service.CreateErrorCallback(
                ErrorClass=UpdateError[ActivityTypeGQLModel],
                code='9f6d73c2-3b6d-4b28-a13c-1c7e7c5a1004',
                location='activity_type_move',
                _input=activity_type,
                _entity=ActivityTypeGQLModel.from_dataclass(db_row),
            ),
            OK=ActivityTypeGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Delete an ActivityType',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[DeleteError, ActivityTypeGQLModel](roles=ROLES_ACTIVITY_TYPE_DELETE),
            UserRoleProviderExtension[DeleteError, ActivityTypeGQLModel](),
            RbacProviderExtension[DeleteError, ActivityTypeGQLModel](),
            LoadDataExtension[DeleteError, ActivityTypeGQLModel](),
        ],
    )
    async def activity_type_delete(
        self,
        info: ApplicationInfo,
        activity_type: ActivityTypeDeleteGQLModel,
        db_row: typing.Any,
        rbacobject_id: IDType,
        user_roles: typing.List[dict],
    ) -> typing.Optional[DeleteError[ActivityTypeGQLModel]]:
        service = info.ServiceCtx.Services.ActivityTypeService
        return await service.ExecuteServiceMethod(
            service.Delete(ctx=info.ServiceCtx, entity=activity_type),
            Error=service.CreateErrorCallback(
                ErrorClass=DeleteError[ActivityTypeGQLModel],
                code='9f6d73c2-3b6d-4b28-a13c-1c7e7c5a1003',
                location='activity_type_delete',
                _input=activity_type,
                _entity=ActivityTypeGQLModel.from_dataclass(db_row),
            ),
            OK=lambda result: None,
        )