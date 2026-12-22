<script lang="ts">
  interface Props {
    id: string;
    label: string;
    options: ReadonlyArray<readonly [value: string, label: string]>;
    value: string;
  }

  let { id, label, options, value = $bindable() }: Props = $props();
</script>

<div class="field">
  <label for={id}>{label}</label>
  <select {id} bind:value>
    {#each options as [optionValue, optionLabel] (optionValue)}
      <option value={optionValue}>{optionLabel}</option>
    {/each}
  </select>
</div>
