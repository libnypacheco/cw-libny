"""Filter Revit elements by type and publish to a target model."""

from pydantic import Field
from speckle_automate import (
    AutomateBase,
    AutomationContext,
    execute_automate_function,
)
from specklepy.objects import Base

from flatten import flatten_base


class FunctionInputs(AutomateBase):
    """User-configurable inputs for the element filter function."""

    element_type: str = Field(
        title="Element type",
        description="Elements whose 'type' property matches this value "
        "will be filtered and published to the target model.",
    )
    target_model_name: str = Field(
        title="Target model name",
        description="The Speckle model name/path to publish the filtered elements to.",
    )


def automate_function(
    automate_context: AutomationContext,
    function_inputs: FunctionInputs,
) -> None:
    """Filter elements by type and publish matches to a target model."""
    version_root_object = automate_context.receive_version()

    matching_elements = [
        element
        for element in flatten_base(version_root_object)
        if getattr(element, "type", None) == function_inputs.element_type
    ]

    count = len(matching_elements)

    if count > 0:
        root = Base()
        root.elements = matching_elements

        automate_context.create_new_version_in_project(
            root_object=root,
            model_name=function_inputs.target_model_name,
            version_message=f"Filtered {count} elements of type "
            f"'{function_inputs.element_type}'",
        )

        automate_context.attach_success_to_objects(
            category="Type Filter",
            object_ids=[e.id for e in matching_elements],
            message=f"Published to '{function_inputs.target_model_name}'",
        )
        automate_context.mark_run_success(
            f"Found and published {count} elements of type "
            f"'{function_inputs.element_type}'"
        )
    else:
        automate_context.mark_run_failed(
            f"No elements found with type '{function_inputs.element_type}'"
        )


if __name__ == "__main__":
    execute_automate_function(automate_function, FunctionInputs)
