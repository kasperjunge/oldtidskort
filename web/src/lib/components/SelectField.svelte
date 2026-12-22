<script lang="ts">
  interface Props {
    id: string;
    label: string;
    options: ReadonlyArray<readonly [value: string, label: string]>;
    value: string;
  }

  let { id, label, options, value = $bindable() }: Props = $props();
</script>

<!-- Label and select are siblings (not nested) so the layer body's grid lays them out. -->
<label for={id}>{label}</label>
<select {id} bind:value>
  {#each options as [optionValue, optionLabel] (optionValue)}
    <option value={optionValue}>{optionLabel}</option>
  {/each}
</select>
