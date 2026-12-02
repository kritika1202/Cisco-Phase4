import { useEffect, useRef, useState, type FormEvent } from 'react'

import { deviceApi, type Device, type DeviceCreate, type DeviceStatus, type DeviceType } from './api'

type AddDeviceDialogProps = {
  onClose: () => void
  onCreated: (device: Device) => void
}

function AddDeviceDialog({ onClose, onCreated }: AddDeviceDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const [form, setForm] = useState<DeviceCreate>({
    name: '',
    device_type: 'router',
    ip_address: '',
    status: 'online',
  })
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    dialogRef.current?.showModal()
    return () => dialogRef.current?.close()
  }, [])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      const created = await deviceApi.create({ ...form, name: form.name.trim() })
      onCreated(created)
      dialogRef.current?.close()
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to register this device.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <dialog
      ref={dialogRef}
      className="add-dialog"
      aria-labelledby="add-device-title"
      onClose={onClose}
      onCancel={(event) => {
        if (submitting) event.preventDefault()
      }}
    >
      <div className="dialog-heading">
        <div>
          <p className="eyebrow">DEVICE INVENTORY</p>
          <h2 id="add-device-title">Register a device</h2>
        </div>
        <button
          className="dialog-close"
          type="button"
          aria-label="Close registration form"
          disabled={submitting}
          onClick={() => dialogRef.current?.close()}
        >
          ×
        </button>
      </div>

      <form className="device-form" onSubmit={handleSubmit}>
        <label className="form-field form-wide">
          <span>Device name</span>
          <input
            autoFocus
            name="name"
            type="text"
            required
            minLength={1}
            maxLength={120}
            value={form.name}
            onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))}
            placeholder="e.g. North-Wing-Router-01"
          />
        </label>
        <label className="form-field">
          <span>Device type</span>
          <select
            name="device_type"
            required
            value={form.device_type}
            onChange={(event) => setForm((current) => ({ ...current, device_type: event.target.value as DeviceType }))}
          >
            <option value="router">Router</option>
            <option value="switch">Switch</option>
            <option value="server">Server</option>
          </select>
        </label>
        <label className="form-field">
          <span>Status</span>
          <select
            name="status"
            required
            value={form.status}
            onChange={(event) => setForm((current) => ({ ...current, status: event.target.value as DeviceStatus }))}
          >
            <option value="online">Online</option>
            <option value="offline">Offline</option>
          </select>
        </label>
        <label className="form-field form-wide">
          <span>IP address</span>
          <input
            name="ip_address"
            type="text"
            inputMode="text"
            autoComplete="off"
            required
            value={form.ip_address}
            onChange={(event) => setForm((current) => ({ ...current, ip_address: event.target.value }))}
            placeholder="e.g. 192.168.60.40"
          />
        </label>

        {error && <p className="form-error form-wide" role="alert">{error}</p>}

        <div className="form-actions form-wide">
          <button className="cancel-button" type="button" disabled={submitting} onClick={() => dialogRef.current?.close()}>
            Cancel
          </button>
          <button className="submit-button" type="submit" disabled={submitting}>
            {submitting ? 'Registering…' : 'Register device'}
          </button>
        </div>
      </form>
    </dialog>
  )
}

export default AddDeviceDialog