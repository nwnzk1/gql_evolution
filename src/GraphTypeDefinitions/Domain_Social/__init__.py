import strawberry

from .ActivityGQLModel import ActivityGQLModel, ActivityInputFilter, ActivityMutation, ActivityQuery
from .ActivityTypeGQLModel import ActivityTypeGQLModel, ActivityTypeInputFilter, ActivityTypeMutation, ActivityTypeQuery


@strawberry.interface(description='Social domain queries')
class Query_Domain_Social(ActivityQuery, ActivityTypeQuery):
    pass


@strawberry.interface(description='Social domain mutations')
class Mutation_Domain_Social(ActivityMutation, ActivityTypeMutation):
    pass


__all__ = [
    'ActivityGQLModel',
    'ActivityInputFilter',
    'ActivityTypeGQLModel',
    'ActivityTypeInputFilter',
    'Query_Domain_Social',
    'Mutation_Domain_Social',
]