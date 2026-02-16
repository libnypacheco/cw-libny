"""Filter Revit elements by material name and publish to a target model."""

from pydantic import Field
from speckle_automate import (
    AutomateBase,
    AutomationContext,
    execute_automate_function,
)
from specklepy.objects import Base

from flatten import flatten_base


class FunctionInputs(AutomateBase):
    """User-configurable inputs for the material filter function."""

    material_name: str = Field(
        title="Material name",
        description="Elements with this materialName (in the 'Material Quantities' "
        "property set) will be filtered and published to the target model.",
    )
    target_model_name: str = Field(
        title="Target model name",
        description="The Speckle model name/path to publish the filtered elements to.",
    )


def has_material(element: Base, material_name: str) -> bool:
    """Check if an element has the given materialName in @Material Quantities."""
    material_quantities = getattr(element, "@Material Quantities", None)
    if material_quantities is None:
        return False

    items = (
        material_quantities
        if isinstance(material_quantities, list)
        else [material_quantities]
    )
    return any(
        getattr(mq, "materialName", None) == material_name for mq in items
    )


def automate_function(
    automate_context: AutomationContext,
    function_inputs: FunctionInputs,
) -> None:
    """Filter elements by material name and publish matches to a target model."""
    version_root_object = automate_context.receive_version()

    matching_elements = [
        element
        for element in flatten_base(version_root_object)
        if has_material(element, function_inputs.material_name)
    ]

    count = len(matching_elements)

    if count > 0:
        root = Base()
        root.elements = matching_elements

        automate_context.create_new_version_in_project(
            root_object=root,
            model_name=function_inputs.target_model_name,
            version_message=f"Filtered {count} elements with material "
            f"'{function_inputs.material_name}'",
        )

        automate_context.attach_success_to_objects(
            category="Material Filter",
            object_ids=[e.id for e in matching_elements],
            message=f"Published to '{function_inputs.target_model_name}'",
        )
        automate_context.mark_run_success(
            f"Found and published {count} elements with material "
            f"'{function_inputs.material_name}'"
        )
    else:
        automate_context.mark_run_failed(
            f"No elements found with material '{function_inputs.material_name}'"
        )


if __name__ == "__main__":
    execute_automate_function(automate_function, FunctionInputs)
