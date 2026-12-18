/*
 * Copyright 2012-2025 the original author or authors.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      https://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

package org.springframework.samples.petclinic.owner;

import java.io.IOException;
import java.lang.reflect.Proxy;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;

import org.springframework.beans.MutablePropertyValues;
import org.springframework.context.support.ResourceBundleMessageSource;
import org.springframework.format.support.DefaultFormattingConversionService;
import org.springframework.validation.BindingResult;
import org.springframework.validation.FieldError;
import org.springframework.web.bind.WebDataBinder;
import org.springframework.web.servlet.mvc.support.RedirectAttributesModelMap;

/**
 * TextTest rig for the "Add New Pet" form: see {@code src/test/texttest/pets}.
 * <p>
 * Reads a scenario from plain files in the working folder (the TextTest sandbox), submits
 * the form to the real {@link PetController} the way Spring MVC would, and prints what
 * happened. It makes no assertions: TextTest compares the printout with the approved one.
 * <ul>
 * <li>{@code owner.txt}: the owner's first and last name.</li>
 * <li>{@code pet_types.txt}: the pet types, one per line.</li>
 * <li>{@code pets.csv}: the owner's pets, {@code name,birth date,type}, no header.
 * Optional.</li>
 * <li>{@code form.txt}: the submitted form fields, {@code field=value}, one per line. A
 * field that isn't listed isn't sent. Optional: no file is an empty form.</li>
 * </ul>
 * No Spring context or database is started: the repositories are small fakes.
 */
public final class PetFormTestRig {

	private PetFormTestRig() {
	}

	public static void main(String[] args) throws IOException {
		List<PetType> petTypes = readPetTypes(Path.of("pet_types.txt"));
		Owner owner = readOwner(Path.of("owner.txt"), Path.of("pets.csv"), petTypes);

		System.out.println("Owner: " + owner.getFirstName() + " " + owner.getLastName());
		printPets(owner);

		MutablePropertyValues form = readForm(Path.of("form.txt"));
		System.out.println();
		System.out.println("Submitted form:");
		if (form.isEmpty()) {
			System.out.println("  (no fields)");
		}
		form.forEach(field -> System.out.println("  " + field.getName() + "=" + field.getValue()));

		List<Owner> saved = new ArrayList<>();
		PetTypeRepository petTypeRepository = fakePetTypeRepository(petTypes);
		PetController controller = new PetController(fakeOwnerRepository(saved), petTypeRepository);

		Pet pet = controller.findPet(1, null);
		BindingResult result = bindForm(form, pet, controller, petTypeRepository);

		RedirectAttributesModelMap redirectAttributes = new RedirectAttributesModelMap();
		String view = controller.processCreationForm(owner, pet, result, redirectAttributes);

		System.out.println();
		System.out.println("Next page: " + view);
		redirectAttributes.getFlashAttributes()
			.forEach((name, value) -> System.out.println("Flash " + name + ": " + value));
		printErrors(result);
		for (Owner savedOwner : saved) {
			System.out.println();
			System.out.println("Saved owner " + savedOwner.getFirstName() + " " + savedOwner.getLastName());
			printPets(savedOwner);
		}
	}

	/**
	 * Fill in the pet from the form fields and validate it, as Spring MVC does: with the
	 * controller's own binder setup (allowed fields, PetValidator) and the formatters the
	 * web layer registers.
	 */
	private static BindingResult bindForm(MutablePropertyValues form, Pet pet, PetController controller,
			PetTypeRepository petTypes) {
		DefaultFormattingConversionService conversions = new DefaultFormattingConversionService();
		conversions.addFormatter(new PetTypeFormatter(petTypes));
		WebDataBinder binder = new WebDataBinder(pet, "pet");
		binder.setConversionService(conversions);
		controller.initPetBinder(binder);
		binder.bind(form);
		binder.validate();
		return binder.getBindingResult();
	}

	private static List<PetType> readPetTypes(Path file) throws IOException {
		List<PetType> types = new ArrayList<>();
		for (String line : readLines(file)) {
			PetType type = new PetType();
			type.setId(types.size() + 1);
			type.setName(line);
			types.add(type);
		}
		return types;
	}

	private static Owner readOwner(Path ownerFile, Path petsFile, List<PetType> petTypes) throws IOException {
		String[] names = readLines(ownerFile).get(0).split(" ", 2);
		Owner owner = new Owner();
		owner.setId(1);
		owner.setFirstName(names[0]);
		owner.setLastName(names[1]);
		for (String line : readLines(petsFile)) {
			String[] fields = line.split(",", -1);
			Pet pet = new Pet();
			pet.setId(owner.getPets().size() + 1);
			pet.setName(fields[0]);
			pet.setBirthDate(LocalDate.parse(fields[1]));
			pet.setType(petTypes.stream()
				.filter(type -> type.getName().equals(fields[2]))
				.findFirst()
				.orElseThrow(() -> new IllegalArgumentException("Unknown pet type in pets.csv: " + fields[2])));
			owner.addPet(pet);
		}
		return owner;
	}

	private static MutablePropertyValues readForm(Path file) throws IOException {
		MutablePropertyValues form = new MutablePropertyValues();
		if (Files.exists(file)) {
			for (String line : Files.readAllLines(file, StandardCharsets.UTF_8)) {
				if (!line.isEmpty()) {
					String[] field = line.split("=", 2);
					form.add(field[0], field.length > 1 ? field[1] : "");
				}
			}
		}
		return form;
	}

	/** Non-empty lines of a file, or none if the file doesn't exist. */
	private static List<String> readLines(Path file) throws IOException {
		if (!Files.exists(file)) {
			return Collections.emptyList();
		}
		return Files.readAllLines(file, StandardCharsets.UTF_8).stream().filter(line -> !line.isBlank()).toList();
	}

	private static void printPets(Owner owner) {
		System.out.println("Pets:");
		if (owner.getPets().isEmpty()) {
			System.out.println("  (none)");
		}
		for (Pet pet : owner.getPets()) {
			String type = pet.getType() != null ? pet.getType().getName() : "no type";
			String id = pet.isNew() ? "new" : "id " + pet.getId();
			System.out.println("  " + pet.getName() + " (" + type + ", born " + pet.getBirthDate() + ", " + id + ")");
		}
	}

	/** Each error with its code, and the message the form shows a user in English. */
	private static void printErrors(BindingResult result) {
		if (!result.hasErrors()) {
			return;
		}
		ResourceBundleMessageSource messages = new ResourceBundleMessageSource();
		messages.setBasename("messages/messages");
		messages.setDefaultEncoding("UTF-8");
		// Without this, a machine in another region would pick e.g. messages_de.
		messages.setFallbackToSystemLocale(false);
		System.out.println("Errors:");
		for (FieldError error : result.getFieldErrors()) {
			System.out.println("  " + error.getField() + ": " + messages.getMessage(error, Locale.ENGLISH) + " ["
					+ error.getCode() + "]");
		}
	}

	private static OwnerRepository fakeOwnerRepository(List<Owner> saved) {
		return fake(OwnerRepository.class, (method, args) -> {
			if (method.equals("saveAndFlush")) {
				saved.add((Owner) args[0]);
				return args[0];
			}
			return null;
		});
	}

	private static PetTypeRepository fakePetTypeRepository(List<PetType> petTypes) {
		return fake(PetTypeRepository.class, (method, args) -> method.equals("findPetTypes") ? petTypes : null);
	}

	private interface FakeMethod {

		/** Return the result, or null if the fake doesn't support the method. */
		Object call(String method, Object[] args);

	}

	/** A repository that supports only the methods the form uses, and fails on others. */
	private static <T> T fake(Class<T> type, FakeMethod methods) {
		Object fake = Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[] { type }, (proxy, method, args) -> {
			Object result = methods.call(method.getName(), args);
			if (result == null) {
				throw new UnsupportedOperationException(
						"The test rig's fake " + type.getSimpleName() + " doesn't support " + method.getName());
			}
			return result;
		});
		return type.cast(fake);
	}

}
