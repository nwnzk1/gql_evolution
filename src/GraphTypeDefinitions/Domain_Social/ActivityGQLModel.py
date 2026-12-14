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
    createInputs2,
)

from src.GraphTypeDefinitions.ApplicationInfo import ApplicationInfo
from src.GraphTypeDefinitions.BaseGQLModel import BaseGQLModel, IDType

ActivityTypeGQLModel = typing.Annotated['ActivityTypeGQLModel', strawberry.lazy('.ActivityTypeGQLModel')]
UserGQLModel = typing.Annotated['UserGQLModel', strawberry.lazy('src.GraphTypeDefinitions.Domain_UG.UserGQLModel')]

# Role (roletype.name) potrebne pro jednotlive operace. Kazda zmena ma vlastni vstupni typ
# s jen povolenymi poli a vlastni seznam roli; sirsi okruh uzivatelu smi menit jen bezne udaje,
# citlivejsi zmeny (vazby aktivity) smi jen uzsi okruh.
ROLES_ACTIVITY_INSERT = ['administrátor']
ROLES_ACTIVITY_UPDATE = ['administrátor', 'plánovací administrátor']  # pouze title a content
ROLES_ACTIVITY_REASSIGN = ['administrátor']
ROLES_ACTIVITY_DELETE = ['administrátor']


@createInputs2
class ActivityInputFilter:
    id: IDType
    entity_id: IDType
    entity_type_id: IDType
    activity_type_id: IDType
    actor_id: IDType
    title: str
    content: str


@strawberry.federation.type(keys=['id'], description='Entity representing an Activity')
class ActivityGQLModel(BaseGQLModel):
    LoaderName = 'ActivityModel'

    entity_id: typing.Optional[IDType] = strawberry.field(default=None, description='Id of the related entity', permission_classes=[OnlyForAuthentized])
    entity_type_id: typing.Optional[IDType] = strawberry.field(default=None, description='Type of the related entity', permission_classes=[OnlyForAuthentized])
    activity_type_id: typing.Optional[IDType] = strawberry.field(default=None, description='Activity type id', permission_classes=[OnlyForAuthentized])
    actor_id: typing.Optional[IDType] = strawberry.field(default=None, description='User who caused the activity', permission_classes=[OnlyForAuthentized])
    title: typing.Optional[str] = strawberry.field(default=None, description='Short title of the activity', permission_classes=[OnlyForAuthentized])
    content: typing.Optional[str] = strawberry.field(default=None, description='Additional description of the activity', permission_classes=[OnlyForAuthentized])

    # Pozn.: ScalarResolver cte cizi klic pres getattr(self, ...), ale na instanci je hodnota None
    # (skutecna data jsou v self._dbdata), proto vztahy resolvujeme pres get_db_value.
    @strawberry.field(
        description='Type of the activity',
        permission_classes=[OnlyForAuthentized],
    )
    async def activity_type(self, info: ApplicationInfo) -> typing.Optional[ActivityTypeGQLModel]:
        from .ActivityTypeGQLModel import ActivityTypeGQLModel as _ActivityTypeGQLModel

        activity_type_id = self.get_db_value('activity_type_id')
        if activity_type_id is None:
            return None
        return await _ActivityTypeGQLModel.resolve_reference(info=info, id=activity_type_id)

    @strawberry.field(
        description='User who caused the activity',
        permission_classes=[OnlyForAuthentized],
    )
    async def actor(self, info: ApplicationInfo) -> typing.Optional[UserGQLModel]:
        # UserGQLModel je externi (federation) stub, vracime jen referenci na uzivatele.
        from src.GraphTypeDefinitions.Domain_UG.UserGQLModel import UserGQLModel as _UserGQLModel

        actor_id = self.get_db_value('actor_id')
        if actor_id is None:
            return None
        return _UserGQLModel(id=actor_id)


@strawberry.interface(description='Activity queries')
class ActivityQuery:
    activity_by_id: typing.Optional[ActivityGQLModel] = strawberry.field(
        description='Get an activity by id',
        permission_classes=[OnlyForAuthentized],
        resolver=ActivityGQLModel.load_with_loader,
    )
    activity_page: typing.List[ActivityGQLModel] = strawberry.field(
        description='Get a page of activities',
        permission_classes=[OnlyForAuthentized],
        resolver=PageResolver[ActivityGQLModel](whereType=ActivityInputFilter),
    )


@strawberry.input(description='Input type for creating an Activity')
class ActivityInsertGQLModel(InputModelMixin):
    getLoader = ActivityGQLModel.getLoader

    id: typing.Optional[IDType] = strawberry.field(description='Activity id', default=None)
    entity_id: typing.Optional[IDType] = strawberry.field(description='Id of the related entity', default=None)
    entity_type_id: typing.Optional[IDType] = strawberry.field(description='Type of the related entity', default=None)
    activity_type_id: typing.Optional[IDType] = strawberry.field(description='Activity type id', default=None)
    actor_id: typing.Optional[IDType] = strawberry.field(description='Actor user id', default=None)
    title: typing.Optional[str] = strawberry.field(description='Short title', default=None)
    content: typing.Optional[str] = strawberry.field(description='Description', default=None)
    createdby_id: strawberry.Private[IDType] = None
    rbacobject_id: strawberry.Private[IDType] = None


@strawberry.input(description='Input type for updating the text of an Activity (title, content only)')
class ActivityUpdateGQLModel:
    id: IDType = strawberry.field(description='Activity id')
    lastchange: datetime.datetime = strawberry.field(description='Timestamp')
    title: typing.Optional[str] = strawberry.field(description='Short title', default=strawberry.UNSET)
    content: typing.Optional[str] = strawberry.field(description='Description', default=strawberry.UNSET)
    changedby_id: strawberry.Private[IDType] = None


@strawberry.input(description='Input type for changing the links of an Activity (type, actor, related entity)')
class ActivityReassignGQLModel:
    id: IDType = strawberry.field(description='Activity id')
    lastchange: datetime.datetime = strawberry.field(description='Timestamp')
    entity_id: typing.Optional[IDType] = strawberry.field(description='Id of the related entity', default=strawberry.UNSET)
    entity_type_id: typing.Optional[IDType] = strawberry.field(description='Type of the related entity', default=strawberry.UNSET)
    activity_type_id: typing.Optional[IDType] = strawberry.field(description='Activity type id', default=strawberry.UNSET)
    actor_id: typing.Optional[IDType] = strawberry.field(description='Actor user id', default=strawberry.UNSET)
    changedby_id: strawberry.Private[IDType] = None


@strawberry.input(description='Input type for deleting an Activity')
class ActivityDeleteGQLModel:
    id: IDType = strawberry.field(description='Activity id')
    lastchange: datetime.datetime = strawberry.field(description='Last change timestamp')


@strawberry.interface(description='Activity mutations')
class ActivityMutation:
    from .ActivityTypeGQLModel import ActivityTypeGQLModel

    @strawberry.mutation(
        description='Insert an Activity',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[InsertError, ActivityGQLModel](roles=ROLES_ACTIVITY_INSERT),
            UserRoleProviderExtension[InsertError, ActivityGQLModel](),
            RbacProviderExtension[InsertError, ActivityGQLModel](),
            LoadDataExtension[InsertError, ActivityGQLModel](getLoader=ActivityTypeGQLModel.getLoader, primary_key_name='activity_type_id'),
        ],
    )
    async def activity_insert(
        self,
        info: ApplicationInfo,
        activity: ActivityInsertGQLModel,
        db_row: typing.Any,
        rbacobject_id: IDType,
        user_roles: typing.List[dict],
    ) -> typing.Union[ActivityGQLModel, InsertError[ActivityGQLModel]]:
        activity.rbacobject_id = rbacobject_id
        service = info.ServiceCtx.Services.ActivityService
        return await service.ExecuteServiceMethod(
            service.Create(ctx=info.ServiceCtx, entity=activity),
            Error=service.CreateErrorCallback(
                ErrorClass=InsertError[ActivityGQLModel],
                code='9f6d73c2-3b6d-4b28-a13c-1c7e7c5a2001',
                location='activity_insert',
                _input=activity,
            ),
            OK=ActivityGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Update title and content of an Activity',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[UpdateError, ActivityGQLModel](roles=ROLES_ACTIVITY_UPDATE),
            UserRoleProviderExtension[UpdateError, ActivityGQLModel](),
            RbacProviderExtension[UpdateError, ActivityGQLModel](),
            LoadDataExtension[UpdateError, ActivityGQLModel](),
        ],
    )
    async def activity_update(
        self,
        info: ApplicationInfo,
        activity: ActivityUpdateGQLModel,
        db_row: typing.Any,
        rbacobject_id: IDType,
        user_roles: typing.List[dict],
    ) -> typing.Union[ActivityGQLModel, UpdateError[ActivityGQLModel]]:
        service = info.ServiceCtx.Services.ActivityService
        return await service.ExecuteServiceMethod(
            service.Update(ctx=info.ServiceCtx, entity=activity),
            Error=service.CreateErrorCallback(
                ErrorClass=UpdateError[ActivityGQLModel],
                code='9f6d73c2-3b6d-4b28-a13c-1c7e7c5a2002',
                location='activity_update',
                _input=activity,
                _entity=ActivityGQLModel.from_dataclass(db_row),
            ),
            OK=ActivityGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Change the links of an Activity (activity type, actor, related entity)',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[UpdateError, ActivityGQLModel](roles=ROLES_ACTIVITY_REASSIGN),
            UserRoleProviderExtension[UpdateError, ActivityGQLModel](),
            RbacProviderExtension[UpdateError, ActivityGQLModel](),
            LoadDataExtension[UpdateError, ActivityGQLModel](),
        ],
    )
    async def activity_reassign(
        self,
        info: ApplicationInfo,
        activity: ActivityReassignGQLModel,
        db_row: typing.Any,
        rbacobject_id: IDType,
        user_roles: typing.List[dict],
    ) -> typing.Union[ActivityGQLModel, UpdateError[ActivityGQLModel]]:
        service = info.ServiceCtx.Services.ActivityService
        return await service.ExecuteServiceMethod(
            service.Update(ctx=info.ServiceCtx, entity=activity),
            Error=service.CreateErrorCallback(
                ErrorClass=UpdateError[ActivityGQLModel],
                code='9f6d73c2-3b6d-4b28-a13c-1c7e7c5a2004',
                location='activity_reassign',
                _input=activity,
                _entity=ActivityGQLModel.from_dataclass(db_row),
            ),
            OK=ActivityGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Delete an Activity',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[DeleteError, ActivityGQLModel](roles=ROLES_ACTIVITY_DELETE),
            UserRoleProviderExtension[DeleteError, ActivityGQLModel](),
            RbacProviderExtension[DeleteError, ActivityGQLModel](),
            LoadDataExtension[DeleteError, ActivityGQLModel](),
        ],
    )
    async def activity_delete(
        self,
        info: ApplicationInfo,
        activity: ActivityDeleteGQLModel,
        db_row: typing.Any,
        rbacobject_id: IDType,
        user_roles: typing.List[dict],
    ) -> typing.Optional[DeleteError[ActivityGQLModel]]:
        service = info.ServiceCtx.Services.ActivityService
        return await service.ExecuteServiceMethod(
            service.Delete(ctx=info.ServiceCtx, entity=activity),
            Error=service.CreateErrorCallback(
                ErrorClass=DeleteError[ActivityGQLModel],
                code='9f6d73c2-3b6d-4b28-a13c-1c7e7c5a2003',
                location='activity_delete',
                _input=activity,
                _entity=ActivityGQLModel.from_dataclass(db_row),
            ),
            OK=lambda result: None,
        )